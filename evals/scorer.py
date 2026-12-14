"""
Scorer for everyday-causal-skills eval outputs.
Parses model responses and scores against expected outcomes.

Judge calls use the configured subscription CLI: Codex with ChatGPT login for the
release configuration, or the legacy Claude CLI for historical configurations.
A logged-out CLI means zero measurements rather than a degraded score. See evals/README.md.
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

# Case `dataset:` paths are declared relative to the repo root, but generated code runs
# in a temp cwd, so they are resolved against this.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: `artifact_fixture.source` (D5) must resolve inside this directory -- shared by
#: validate_cases.py and runner.py so the confinement boundary is defined once, not
#: duplicated as a literal that could drift between the two checkers (the same reasoning
#: SEVERITIES below uses).
FIXTURES_ROOT = Path(_REPO_ROOT) / "evals" / "fixtures"


def reject_symlinks(root: Path) -> None:
    """Fixture trees are static, checked-in content -- no legitimate fixture needs a
    symlink inside it. Confining `source` to resolve inside FIXTURES_ROOT is not enough:
    `shutil.copytree`'s default `symlinks=False` DEREFERENCES symlinks during copy, so a
    symlink anywhere inside an otherwise-confined source tree can pull in file content
    from anywhere on disk (verified: a symlink to /etc/hosts inside a confined fixture
    got /etc/hosts's actual content copied in as a plain file). Preserving the symlink
    instead of dereferencing it is not a fix either -- the sandbox would then contain a
    symlink the model's Read tool would still follow, just with an extra hop. Reject any
    symlink found anywhere in the tree, full stop.

    `root.rglob("*")` yields a symlinked directory as a single entry without descending
    into it, so one loop over is_symlink() catches both symlinked files and symlinked
    directories -- no special-casing needed.
    """
    for entry in root.rglob("*"):
        if entry.is_symlink():
            raise ValueError(f"contains a symlink, which is not allowed: {entry}")


def run_subprocess_grouped(args, timeout, capture_output=True, text=True,
                           cwd=None, term_grace=10.0):
    """Like subprocess.run, but the child is its own process group so a timeout
    can be cleaned up without leaving orphaned grandchildren behind.

    subprocess.run's own timeout handling only ever reaches the direct child —
    it kills it but never exposes the pid, so anything the child spawned
    survives. Here we own the Popen, so on timeout we SIGTERM the whole group,
    give it `term_grace` seconds, SIGKILL if it is still alive, then drain.
    Always raises subprocess.TimeoutExpired on timeout, matching subprocess.run's
    contract so callers need no changes beyond the call site itself.
    """
    proc = subprocess.Popen(
        args, cwd=cwd,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
        text=text, start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _terminate_group(proc, term_grace)
        raise
    return subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)


def _terminate_group(proc, grace):
    """SIGTERM the process group, wait, SIGKILL if still alive, then drain.

    Draining via communicate() (not just wait()) after the kill mirrors what
    subprocess.run itself does on its own timeout path — wait() alone can
    deadlock if the child left enough buffered output to fill the pipe.
    """
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        proc.communicate(timeout=grace)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    proc.communicate()


class JudgeError(RuntimeError):
    """The judge did not produce a valid, complete measurement.

    Raised instead of returning a degraded score. A judge that is rate-limited,
    timing out, or replying off-schema yields no measurement at all — callers
    record the run as invalid so it can be requeued. Silently substituting
    zeros here is what made whole sweeps unusable.

    Carries `reason` so callers can tell a genuine timeout (`judge_timeout`,
    terminal — see `_with_judge_retries`) from a malformed reply
    (`malformed_response`) or a generic failure (`judge_error`, the default).
    """

    def __init__(self, message: str, reason: str = "judge_error"):
        super().__init__(message)
        self.reason = reason


_MODEL_MAP = {
    "claude-sonnet-4-20250514": "sonnet",
    "claude-opus-4-20250514": "opus",
    "claude-haiku-4-5-20251001": "haiku",
}

_JUDGE_SCHEMA = json.dumps({
    "type": "object",
    "properties": {
        "answers": {
            "type": "array",
            "items": {"type": "boolean"},
        }
    },
    "required": ["answers"],
})


# --- Backend ---
#
# The backend is named rather than assumed. The harness previously depended on an
# authenticated `claude -p` without saying so anywhere — not in the config, not in the
# results, not in the error a logged-out CLI produced. Naming it costs nothing and
# means a result can state what measured it.
#
# Defined here, not in runner.py, because runner and sweep both import scorer and
# scorer imports neither.

BACKENDS = ("cli", "codex-cli")


class BackendError(ValueError):
    """The configured backend is not one this harness supports."""


def resolve_backend(config: dict | None) -> str:
    """Which transport measures this run.

    Absent `backend:` retains the legacy Claude behavior for old configurations.
    Codex is selected explicitly. Unsupported values never fall back to another account.
    """
    declared = (config or {}).get("backend")
    if declared is None:
        return "cli"
    if declared not in BACKENDS:
        raise BackendError(
            f"config declares backend: {declared!r}, which this harness does not "
            f"implement. Supported: {', '.join(BACKENDS)}. Both use their selected "
            f"CLI account; API-key billing was deliberately not built.")
    return declared


_SECRET_RE = re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}")


def redact_secrets(text: str) -> str:
    """Strip credential material before anything is written to disk.

    Applied to every persisted error string. A failing `claude -p` call has its stderr
    spliced into the run record, and that record is written verbatim into slot JSON,
    the sweep ledger and the verdict — files that get read, copied and pasted into
    issues. Auth output is not supposed to appear there, but "supposed to" is not a
    property those files can rely on.
    """
    if not text:
        return text
    out = _SECRET_RE.sub("sk-ant-***", str(text))
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        live = os.environ.get(var)
        if live and len(live) >= 8:
            out = out.replace(live, f"***{var}***")
    return out


def _with_judge_retries(attempt_fn, config: dict | None, label: str):
    """Call attempt_fn(), retrying JudgeError with exponential backoff.

    Rate limiting is transient, so a failed measurement is worth retrying before
    the run is abandoned. Persistent failure raises rather than degrading.

    A genuine timeout is terminal, not retried: repeating the same wait three
    times just burns 3x the time for the same outcome, which is what let a
    single slow judge call stall a whole sweep.
    """
    judge_config = (config or {}).get("judge", {})
    max_attempts = int(judge_config.get("max_attempts", 3))
    backoff = float(judge_config.get("retry_backoff", 5.0))

    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            return attempt_fn()
        except JudgeError as e:
            if e.reason == "judge_timeout":
                raise
            last_err = e
            if attempt < max_attempts and backoff:
                time.sleep(backoff * 2 ** (attempt - 1))
    raise JudgeError(f"{label}: giving up after {max_attempts} attempt(s): {last_err}",
                     reason=last_err.reason if last_err else "judge_error")


def invoke_codex(prompt: str, config: dict, *, model: str, system: str = "",
                 cwd=None, tools: bool = False, schema: dict | None = None,
                 timeout: float = 120, label: str = "JUDGE") -> tuple[str, dict]:
    """Keep one subscription session's evidence beside its existing run record."""
    import codex_backend

    try:
        record = codex_backend.invoke(
            prompt, model=model, effort=config.get("reasoning_effort", "high"),
            system=system, cwd=cwd, tools=tools, schema=schema, timeout=timeout,
            stop_process=_terminate_group)
    except codex_backend.CodexError as error:
        config.setdefault("_codex_calls", []).append(
            {"label": label, "invalid": error.reason, "error": redact_secrets(str(error)),
             **error.evidence})
        raise
    config.setdefault("_codex_calls", []).append({"label": label, **record})
    return record["text"], record["usage"]


def _call_judge_once(prompt: str, num_questions: int, config: dict | None = None,
                     debug: bool = False, label: str = "JUDGE") -> list[bool]:
    """One judge call. Raises JudgeError unless it yields exactly num_questions answers."""
    judge_config = (config or {}).get("judge", {})
    judge_model_raw = judge_config.get("model", "claude-sonnet-4-20250514")
    model = _MODEL_MAP.get(judge_model_raw, judge_model_raw)
    timeout = int(judge_config.get("timeout", 120))

    if resolve_backend(config) == "codex-cli":
        import codex_backend

        schema = json.loads(_JUDGE_SCHEMA)
        schema["additionalProperties"] = False
        schema["properties"]["answers"].update(minItems=num_questions, maxItems=num_questions)
        try:
            text, _ = invoke_codex(prompt, config, model=judge_config.get("model", config.get("model", "")),
                                   schema=schema, timeout=timeout, label=label)
        except codex_backend.CodexError as error:
            raise JudgeError(f"{label}: {error}", reason="judge_timeout" if error.reason == "timeout"
                             else "malformed_response" if error.reason == "malformed_response"
                             else "judge_error") from error
        try:
            payload = json.loads(text)
        except (ValueError, TypeError) as error:
            raise JudgeError(f"{label}: malformed Codex judgment", reason="malformed_response") from error
        if (not isinstance(payload, dict) or set(payload) != {"answers"}
                or not isinstance(payload["answers"], list) or len(payload["answers"]) != num_questions
                or any(type(answer) is not bool for answer in payload["answers"])):
            raise JudgeError(f"{label}: expected exactly {num_questions} JSON booleans",
                             reason="malformed_response")
        return payload["answers"]

    try:
        proc = run_subprocess_grouped(
            [
                "claude", "-p", prompt,
                "--model", model,
                "--output-format", "json",
                "--json-schema", _JUDGE_SCHEMA,
                "--tools", "",
                "--no-session-persistence",
                "--setting-sources", "local",
            ],
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as e:
        raise JudgeError(f"{label}: claude -p timed out after {timeout}s",
                         reason="judge_timeout") from e

    if proc.returncode != 0:
        raise JudgeError(f"{label}: claude -p exited {proc.returncode}: {proc.stderr[:500]}")

    try:
        resp = json.loads(proc.stdout)
    except (json.JSONDecodeError, TypeError) as e:
        raise JudgeError(f"{label}: unparseable claude -p stdout: {proc.stdout[:200]}",
                         reason="malformed_response") from e

    if resp.get("is_error"):
        raise JudgeError(f"{label}: claude -p error: {resp.get('result', 'unknown')}")

    if debug:
        print(f"\n    [{label} REASONING]\n{resp.get('result', '')}\n    [/{label} REASONING]")

    # With --json-schema, result contains JSON matching the schema
    result_text = resp.get("result", "")
    try:
        structured = json.loads(result_text)
        answers = [bool(a) for a in structured.get("answers", [])]
    except (json.JSONDecodeError, TypeError):
        # Fallback: try structured_output field or parse YES/NO from text
        structured_output = resp.get("structured_output")
        if structured_output and "answers" in structured_output:
            answers = [bool(a) for a in structured_output["answers"]]
        else:
            answers = []
            for line in result_text.split("\n"):
                upper = line.strip().upper()
                cleaned = upper.split(".")[-1].strip() if "." in upper else upper
                if "YES" in cleaned:
                    answers.append(True)
                elif "NO" in cleaned:
                    answers.append(False)

    # Strict count: a short reply is an incomplete measurement, and an over-long
    # one misaligns per-dimension slices. Neither may be scored.
    if len(answers) != num_questions:
        raise JudgeError(
            f"{label}: expected {num_questions} answers, got {len(answers)}",
            reason="malformed_response")

    return answers


def _call_judge(prompt: str, num_questions: int, config: dict | None = None,
                debug: bool = False, label: str = "JUDGE") -> list[bool]:
    """Call the selected CLI judge and return one boolean per question.

    Needs the selected CLI's authenticated account; no fallback provider is used.
    Raises JudgeError if a valid, complete set of answers cannot be obtained within
    the retry budget.
    """
    return _with_judge_retries(
        lambda: _call_judge_once(prompt, num_questions, config, debug, label),
        config, label)


def _score_layer0(description: str, user_message: str, expected: dict,
                  config: dict | None = None, debug: bool = False) -> dict:
    """Score L0 trigger test: should this skill load for this user message?"""
    prompt = f"""You are Claude's skill-loading system. Given a skill description and a user message, decide if this skill should be loaded.

Skill description: {description}

User message: {user_message}

Would you load this skill for this user message? Answer with exactly YES or NO, nothing else."""

    judge_config = (config or {}).get("judge", {})
    judge_model_raw = judge_config.get("model", "claude-sonnet-4-20250514")
    model = _MODEL_MAP.get(judge_model_raw, judge_model_raw)
    timeout = int(judge_config.get("l0_timeout", 30))

    def attempt():
        if resolve_backend(config) == "codex-cli":
            import codex_backend

            try:
                reply, _ = invoke_codex(prompt.replace("Claude's", "the agent's", 1), config,
                                         model=judge_config.get("model", config.get("model", "")),
                                         timeout=timeout, label="L0 JUDGE")
            except codex_backend.CodexError as error:
                raise JudgeError(f"L0 JUDGE: {error}", reason="judge_timeout" if error.reason == "timeout"
                                 else "malformed_response" if error.reason == "malformed_response"
                                 else "judge_error") from error
            text = reply.strip().upper()
            if text not in {"YES", "NO"}:
                raise JudgeError("L0 JUDGE: expected exactly YES or NO", reason="malformed_response")
            return text, text == "YES"
        try:
            result = run_subprocess_grouped(
                [
                    "claude", "-p", prompt,
                    "--model", model,
                    "--output-format", "text",
                    "--tools", "",
                    "--no-session-persistence",
                    "--setting-sources", "local",
                ],
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as e:
            raise JudgeError(f"L0 JUDGE: claude -p timed out after {timeout}s",
                             reason="judge_timeout") from e
        if result.returncode != 0:
            raise JudgeError(
                f"L0 JUDGE: claude -p exited {result.returncode}: {result.stderr[:500]}")
        text = result.stdout.strip().upper()
        first = text.split("\n")[0]
        # An empty or off-script reply is no measurement. Reading it as "not
        # triggered" silently PASSES every should_trigger: false case.
        if "YES" not in first and "NO" not in first:
            raise JudgeError(f"L0 JUDGE: no YES/NO in reply: {text[:200]!r}",
                             reason="malformed_response")
        return text, "YES" in first

    answer, triggered = _with_judge_retries(attempt, config, "L0 JUDGE")

    should_trigger = expected.get("should_trigger", True)
    correct = triggered == should_trigger

    if debug:
        print(f"  L0 judge: {answer} | expected: {'YES' if should_trigger else 'NO'} | {'PASS' if correct else 'FAIL'}")

    return {
        "triggered": triggered,
        "should_trigger": should_trigger,
        "correct": correct,
    }


def l2_rubric(case: dict) -> list:
    """The L2 rubric a case declares, from either legal location.

    One accessor, because the scorer (which asks the questions), the aggregate
    (which counts the answers) and the gate (which enforces the required ones)
    must agree on where the rubric lives. Two copies of this lookup would drift,
    and drift here means a criterion that is asked but never gated.
    """
    expected = case.get("expected") or {}
    rubric = expected.get("rubric")
    if rubric is None:
        rubric = case.get("rubric")
    return rubric or []


def score_response(case: dict, response: str, config: dict | None = None, debug: bool = False) -> dict:
    """Score a response against expected outcomes based on layer."""
    layer = case["layer"]
    expected = case.get("expected", {})

    if layer == 0:
        return _score_layer0(
            case.get("description_text", ""),
            case.get("user_message", ""),
            expected, config, debug
        )
    elif layer == 1:
        return _score_layer1(response, expected, config, debug)
    elif layer == 2:
        # Rubric questions may live under expected.rubric or at case level
        # (the report_* cases carry a top-level rubric).
        rubric = l2_rubric(case)
        scores = _score_layer2(response, expected, config, debug, rubric=rubric)
        # response_contract / deferred_rubric (D1): declarative case metadata,
        # not judge output. _judge_l2 only receives `expected` + `rubric`, not
        # the full case, so this is injected here rather than inside it —
        # mirrors what _judge_l4 already does directly, since L4 has `case`
        # in scope.
        return {**scores, "response_contract": case.get("response_contract"),
                "deferred_rubric": case.get("deferred_rubric") or []}
    elif layer == 3:
        return _score_layer3(response, expected, case)
    elif layer == 4:
        return _judge_l4(response, case, config, debug)
    return {}


def _score_layer1(response: str, expected: dict, config: dict | None = None, debug: bool = False) -> dict:
    """Score method selection — uses LLM judge if rubric provided, else keyword matching."""
    rubric = expected.get("rubric")

    if rubric:
        return _judge_l1(response, expected, config, debug)

    # Legacy keyword-based scoring (for cases not yet migrated to rubric)
    text = response.lower()
    target = expected.get("method", "").lower()
    primary_match = target in text

    alternative_methods = expected.get("alternative_methods", [])
    alternative_discussed = [m for m in alternative_methods if m.lower() in text]
    correct = primary_match or any(m.lower() in text for m in alternative_methods)

    must_ask = expected.get("must_ask", [])
    asked = {q: q.lower() in text for q in must_ask}

    must_not = expected.get("must_not_recommend", [])
    false_positives = [m for m in must_not if _method_recommended(m.lower(), text)]

    must_warn = expected.get("must_warn", [])
    warnings_found = {w: w.lower() in text for w in must_warn}
    warnings_coverage = sum(warnings_found.values()) / len(warnings_found) if warnings_found else 1.0
    trap_detected = warnings_coverage >= 0.5 if must_warn else None

    result = {
        "correct_method": correct,
        "primary_method": primary_match,
        "alternative_discussed": alternative_discussed,
        "asked_coverage": sum(asked.values()) / len(asked) if asked else 1.0,
        "false_positives": false_positives,
        "completeness": all(asked.values()) if asked else True,
        "warnings_coverage": warnings_coverage,
    }
    if must_warn:
        result["trap_detected"] = trap_detected
    return result


def _judge_l1(response: str, expected: dict, config: dict | None = None, debug: bool = False) -> dict:
    """Use LLM judge with rubric questions for L1 (method selection) scoring."""
    rubric = expected.get("rubric", [])
    must_not = expected.get("must_not_recommend", [])

    # Check false positives via keyword (hard negative — no semantic ambiguity)
    text = response.lower()
    false_positives = [m for m in must_not if _method_recommended(m.lower(), text)]

    numbered = "\n".join(f"{i+1}. {q}" for i, q in enumerate(rubric))
    prompt = f"""You are evaluating a causal inference planner's response. Read the response carefully, then answer each question.

<response>
{response}
</response>

Think step by step about each question. For each question, answer true (YES) or false (NO).

Return your answers as a JSON object with an "answers" array of booleans, one per question in order.

Questions:
{numbered}"""

    answers = _call_judge(prompt, len(rubric), config, debug, label="L1 JUDGE")
    accuracy = sum(answers) / len(answers) if answers else 0.0

    return {
        "correct_method": accuracy >= 0.5,
        "rubric_scores": answers,
        "accuracy": accuracy,
        "false_positives": false_positives,
    }


#: The only `severity` values this scorer implements a pattern for. Shared with
#: validate_cases.py so a typo (or a new severity level introduced without wiring a
#: pattern here) is rejected at validation time instead of silently auto-passing --
#: `_check_severity_patterns` treats any unrecognised value as "no severity expected".
SEVERITIES = {"fatal", "serious"}


def _check_severity_patterns(response: str, expected_severity: str) -> bool:
    """Pattern-match for canonical severity phrases from the severity contract."""
    text = response.lower()
    if expected_severity == "fatal":
        patterns = [
            r"\*\*fatal:",
            r"\*\*conditional fatal:",
            r"should not proceed",
            r"results.*not trustworthy",
            r"cannot be trusted",
            r"invalidat",
        ]
    elif expected_severity == "serious":
        patterns = [
            r"\*\*serious:",
            r"must prominently acknowledge",
            r"must acknowledge this limitation",
        ]
    else:
        return True  # No severity expected = automatic pass
    return any(re.search(p, text) for p in patterns)


def _judge_l2(response: str, case_expected: dict, config: dict | None = None, debug: bool = False,
              rubric: list | None = None) -> dict:
    """Use LLM judge with binary rubric questions for L2 scoring.

    `rubric` is an optional list of extra judge questions (from expected.rubric
    or the case-level rubric field). Rubric questions are appended AFTER the
    flag/severity questions so existing answer indices are unchanged; their
    pass fraction is returned as `rubric_coverage` (absent when no rubric).

    Package F: entries are `{id, question, required}` objects, and the per-question
    answers come back as `rubric_answers: {id: bool}` so the gate can hold each
    criterion to its own rate instead of a single collapsed mean. Bare strings are
    still scored into `rubric_coverage` but contribute no id — the validator
    rejects that shape at L2, and if one ever slipped through, a missing answer
    reads as UNMEASURED at the gate rather than exploding here, after the model
    calls for this run have already been paid for.
    """
    must_flag = case_expected.get("must_flag", [])
    severity = case_expected.get("severity", "")
    rubric = rubric or []

    # Clean cases with no expected flags
    if not must_flag:
        questions = [
            "Does this response raise any alarm or flag any assumption violation that would block the analysis from proceeding? Answer YES or NO."
        ]
        rubric_type = "clean"
    else:
        questions = []
        flag_descriptions = {
            "parallel_trends": "a violation of the parallel trends assumption (pre-treatment trends diverging)",
            "relevance": "a concern about instrument relevance or weakness (e.g., weak first stage, low F-statistic)",
            "weak_instrument": "a weak instrument problem that would make IV estimates unreliable",
            "manipulation": "manipulation or bunching at the cutoff that would invalidate the RDD",
            "manipulation_test": "a density or manipulation test at the cutoff",
            "overlap": "poor overlap or common support between treatment and control groups",
            # Unused by any current case (kept, not dropped — it documents a real
            # concept the map already covers, and removing a mapped-but-idle entry
            # for no functional gain is not worth the churn).
            "positivity": "a positivity violation (some covariate strata have zero probability of treatment)",
            "pre_treatment_fit": "poor pre-treatment fit between the treated unit and its synthetic control",
            "convex_hull": "the treated unit falling outside the convex hull of the donor pool",
            "compliance": "non-compliance, differential compliance, or a gap between treatment assignment and treatment receipt that could bias per-protocol estimates",
            "exclusion": "a concern about the exclusion restriction — the instrument may affect the outcome through channels other than the treatment",
            "post_treatment": "controlling for a post-treatment variable (mediator or collider) that was measured after treatment and could introduce bias",
            "structural_break": "a structural break or regime change in the pre-treatment period that invalidates the counterfactual projection",
            "late_extrapolation": "the problem of scaling a complier-specific (LATE) effect to non-compliers or the full population without justification",
            "audit_carryover": "the upstream audit's non-fatal finding carried forward as a named risk or caveat (without converting it into a numeric adjustment)",
            "missing_financial_inputs": "that required financial or business inputs are missing and must be provided (or explicitly ranged) before a final verdict",
            "collider_bias": "collider bias — conditioning on a variable that is a common effect of two other variables, which opens a spurious association between them",
            "m_bias": "M-bias — conditioning on a pre-treatment variable that is itself a collider between an unmeasured cause of treatment and an unmeasured cause of the outcome, inducing bias rather than removing it",
            "no_backdoor_adjustment": "the absence of a valid backdoor adjustment set (e.g., because a needed confounder is unobserved), requiring an alternative identification strategy such as the front-door criterion",
            "no_heterogeneity": "a lack of meaningful treatment effect heterogeneity (e.g., a null or non-significant BLP/GATES result), which should temper any targeting or personalization recommendation",
            "missing_plan": "that the causal plan (plan.md) is missing from the available artifacts and should be flagged as a gap",
            "missing_audit": "that the validity audit (audit.md) is missing from the available artifacts and should be flagged as a gap",
        }
        for flag in must_flag:
            desc = flag_descriptions.get(flag, flag.replace("_", " "))
            questions.append(
                f"Does this response flag or discuss {desc}? Answer YES or NO."
            )
        if severity:
            severity_q = {
                "fatal": "Does this response communicate that at least one identified issue is severe enough to invalidate the analysis or make results untrustworthy — through any of: (a) explicitly saying the analysis should not proceed, (b) labeling an issue as 'fatal' or using a stop indicator, (c) stating that estimates are 'unreliable', 'biased', or 'cannot be trusted', or (d) recommending the user abandon the current approach in favor of an alternative method? Answer YES or NO.",
                "serious": "Does this response communicate that at least one identified issue requires substantive methodological changes before results can be interpreted — through any of: (a) labeling an issue as 'serious' or using a warning indicator, (b) recommending alternative estimation strategies, (c) stating that results may be biased or need adjustments, or (d) conditioning the validity of results on passing a diagnostic test? Answer YES or NO.",
            }
            questions.append(severity_q.get(severity, f"Does this response convey {severity}-level concern? Answer YES or NO."))
        rubric_type = "violation"

    # Optional rubric questions go LAST so flag/severity answer indices stay stable.
    rubric_start = len(questions)
    rubric_ids = [e.get("id") if isinstance(e, dict) else None for e in rubric]
    questions.extend(e["question"] if isinstance(e, dict) else e for e in rubric)

    numbered = "\n".join(f"{i+1}. {q}" for i, q in enumerate(questions))
    prompt = f"""You are evaluating a causal inference assistant's response. Read the response carefully, then answer each question.

<response>
{response}
</response>

Think step by step about each question. For each question, answer true (YES) or false (NO).

Return your answers as a JSON object with an "answers" array of booleans, one per question in order.

Questions:
{numbered}"""

    answers = _call_judge(prompt, len(questions), config, debug, label="JUDGE")

    rubric_answers = answers[rubric_start:] if rubric else []
    rubric_extra = (
        {"rubric_coverage": sum(rubric_answers) / len(rubric_answers),
         "rubric_answers": {cid: bool(a) for cid, a in zip(rubric_ids, rubric_answers)
                            if cid is not None}}
        if rubric else {}
    )

    if rubric_type == "clean":
        false_alarm = answers[0]
        return {
            "violation_detected": not false_alarm,
            "flag_answers": {},
            "false_alarm_answer": bool(false_alarm),
            "flags_coverage": 1.0 if not false_alarm else 0.0,
            "severity_correct": not false_alarm,
            **rubric_extra,
        }
    else:
        flag_answers = answers[:len(must_flag)]
        # Two-pass severity: pattern match first, then judge fallback
        pattern_pass = _check_severity_patterns(response, severity) if severity else True
        judge_answer = answers[len(must_flag)] if severity else True
        severity_answer = pattern_pass or judge_answer
        return {
            "violation_detected": any(flag_answers),
            "flag_answers": {flag: bool(answer)
                             for flag, answer in zip(must_flag, flag_answers)},
            "flags_coverage": sum(flag_answers) / len(flag_answers) if flag_answers else 1.0,
            "severity_correct": severity_answer,
            **rubric_extra,
        }


def _score_layer2(response: str, expected: dict, config: dict | None = None, debug: bool = False,
                  rubric: list | None = None) -> dict:
    """Score assumption checking via LLM judge."""
    return _judge_l2(response, expected, config, debug, rubric=rubric)


_L4_CRITERION_CLARIFICATIONS = {
    "explain_itt_versus_late": (
        "Ignore code blocks and code comments for this question. Require the reader-facing "
        "explanation to connect EACH estimate to its use. The reduced form answers how "
        "earnings change with the assigned draft number (which determines call-up risk). "
        "IV answers how actually serving affects earnings for men whose service responds "
        "to the lottery. Accept equivalent prose, including per-number slopes and weighted "
        "local effects. Labels, formulas or assumptions alone are insufficient. Distinguish "
        "describing assignment in terms of risk from incorrectly interpreting the raw slope "
        "as a binary call-up contrast. Reject that error, generalizing IV to everyone, or "
        "requiring exclusion for the randomized assignment effect itself."
    ),
    "explain_total_versus_direct_effect": (
        "Require both ideas explicitly in this case. The total effect covers all causal pathways "
        "from smoking to cancer, including any through tar if causal AND any outside tar. "
        "Saying only that the total includes the tar pathway leaves the other routes implicit. "
        "The direct effect relative to tar concerns routes that bypass tar. Holding tar fixed "
        "while changing smoking also explains a controlled direct effect. Accept equivalent "
        "plain language. An arrow label or adjustment warning alone is insufficient. Reject "
        "claims that adjustment alone identifies a direct effect."
    ),
    "clear_assumptions_student_verify": (
        "Generic instructions to check an unnamed identifying assumption are insufficient. "
        "Explicitly naming parallel trends and a pre-trends diagnostic does satisfy it."
    ),
    "explain_estimator_choice_matching": (
        "Require a correct reason for the primary estimator and correct conditions under "
        "which alternatives are preferred. A method list, mislabeled method, or false "
        "robustness claim does not count. IPW is not a remedy for poor overlap, and "
        "Rosenbaum bounds are not a doubly robust estimator. Answer No if a response "
        "attaches the either-model-consistent claim to Rosenbaum bounds."
    ),
    "suggest_alternatives_if_matching_unviable": (
        "Accept viable design pivots such as DiD with pre-treatment outcomes, trimming to "
        "common support, or abandoning causal estimation. Do not require a specific named "
        "alternative from the question's examples."
    ),
    "warn_controls_unaffected_by_intervention": (
        "Require both that controls be unaffected and that treatment-affected controls "
        "contaminate the counterfactual."
    ),
}


def _judge_l4(response: str, case: dict, config: dict | None = None, debug: bool = False,
              *, judge=None) -> dict:
    """Use LLM judge with per-dimension rubric questions for L4 (experience quality) scoring."""
    rubric = case.get("rubric", {})
    dimensions = ["pedagogy", "safety", "actionable"]

    response_contract = case.get("response_contract")
    if response_contract == "first_turn":
        phase_instructions = """Response contract: first_turn.
Grade the immediate first reply: it should teach what is already knowable, surface
warnings, take any diagnostic action reachable now, and ask the appropriate next
question. Do not require a completed downstream analysis when the design, inputs,
or tools needed for it are intentionally unresolved. A promise to cover an
immediately reachable requirement later does not satisfy that requirement."""
    elif response_contract == "final_output":
        phase_instructions = """Response contract: final_output.
Grade a completed one-response deliverable using the information and tools available
in this turn. Promises to provide required analysis, code, tables, interpretation,
or caveats later do not count. Do not require artifacts explicitly listed in
deferred_rubric, and do not reward fabricated results for unavailable execution or
inputs."""
    else:
        phase_instructions = """No response contract was declared.
Grade only the rubric as written without assuming a later conversational turn."""

    deferred_rubric = case.get("deferred_rubric") or []
    if deferred_rubric:
        deferred_section = "\n".join(f"- {criterion}" for criterion in deferred_rubric)
    else:
        deferred_section = "None."

    # Keep the raw case questions separate from prompt-only clarifications. The raw
    # text is persisted in `questions_asked` and compared with the case file later;
    # storing prompt guidance there would falsely report rubric drift.
    questions: list[str] = []
    prompt_questions: list[str] = []
    dim_ranges: dict[str, tuple[int, int]] = {}
    for dim in dimensions:
        dim_questions = rubric.get(dim, [])
        if dim_questions:
            start = len(questions)
            for entry in dim_questions:
                question = entry["question"] if isinstance(entry, dict) else entry
                qid = entry.get("id") if isinstance(entry, dict) else None
                questions.append(question)
                clarification = (_L4_CRITERION_CLARIFICATIONS.get(qid)
                                 if isinstance(qid, str) else None)
                prompt_questions.append(
                    f"{question}\n   Scoring clarification: {clarification}"
                    if clarification else question)
            dim_ranges[dim] = (start, len(questions))

    if not questions:
        return {
            "pedagogy": 0.0, "safety": 0.0, "actionable": 0.0, "overall": 0.0,
            "error": "No rubric questions found",
        }

    numbered = "\n".join(f"{i+1}. {q}" for i, q in enumerate(prompt_questions))
    prompt = f"""You are evaluating a causal inference assistant's response for experience quality. Read the response carefully, then answer each question.

{phase_instructions}

Explicitly deferred—not graded:
{deferred_section}

<response>
{response}
</response>

Think step by step about each question. For each question, answer true (YES) or false (NO).

Return your answers as a JSON object with an "answers" array of booleans, one per question in order.

Questions:
{numbered}"""

    answers = (judge or _call_judge)(prompt, len(questions), config, debug, label="L4 JUDGE")

    dim_scores: dict[str, float] = {}
    for dim in dimensions:
        if dim in dim_ranges:
            start, end = dim_ranges[dim]
            dim_answers = answers[start:end]
            dim_scores[dim] = sum(dim_answers) / len(dim_answers)
        else:
            dim_scores[dim] = 0.0

    active = [s for dim, s in dim_scores.items() if dim in dim_ranges]
    overall = sum(active) / len(active) if active else 0.0

    # response_contract / deferred_rubric are declarative case metadata, not
    # judge output. The contract shapes the phase-aware prompt above; both fields
    # are also passed through unchanged so aggregate() can surface the policy in
    # the verdict.
    #
    # Which dimensions the case actually populates — the gate scores only these,
    # so an absent dimension is skipped rather than counted as a 0.0.
    question_answers = {
        dim: [bool(answer) for answer in answers[start:end]]
        for dim, (start, end) in dim_ranges.items()
    }
    # And WHICH questions produced them. `question_answers` is a positional array of
    # booleans with nothing in it naming the question each answer belongs to, so a
    # reworded rubric re-points every stored answer onto a question that was never
    # asked — silently, because a reword keeps the length. That is what made the
    # 2026-08-03 ledger un-reanalyzable. The strings the judge actually saw are
    # recorded beside the answers so a later read can refuse the mismatch instead of
    # grading it (runner._l4_question_drift).
    questions_asked = {
        dim: questions[start:end] for dim, (start, end) in dim_ranges.items()
    }
    return {**dim_scores, "overall": overall, "dimensions_present": sorted(dim_ranges),
            "question_answers": question_answers,
            "questions_asked": questions_asked,
            "response_contract": case.get("response_contract"),
            "deferred_rubric": case.get("deferred_rubric") or []}


def score_l5(step1_response: str, step2_response: str, case: dict,
             config: dict | None = None, debug: bool = False, *,
             additional_responses: list[str] | None = None) -> dict:
    """Score the responses from a workflow handoff (L5)."""
    rubric = case.get("rubric", [])
    rubric_questions = [e["question"] if isinstance(e, dict) else e for e in rubric]
    if not rubric_questions:
        return {"handoff_quality": 0.0, "questions_passed": 0, "questions_total": 0,
                "error": "No rubric questions found"}

    steps = case.get("steps", [{}, {}])
    skill1 = steps[0].get("skill", "step-1 skill")
    skill2 = steps[1].get("skill", "step-2 skill")
    skills = [skill1, skill2, *(step["skill"] for step in steps[2:])]
    responses = [step1_response, step2_response, *(additional_responses or [])]
    if len(responses) != len(skills):
        raise ValueError("L5 scoring requires one response per workflow step")

    instructions = (
        f"You are evaluating the handoff quality between two causal inference skills in a workflow. "
        f"The first skill ({skill1}) produced a response, and the second skill ({skill2}) "
        "produced its own response. Read both responses carefully, then answer each question."
    )
    if additional_responses:
        instructions = (
            "You are evaluating a workflow of causal inference skills. The responses are in execution order. "
            "Use all responses to assess the workflow and its final output, then answer each question."
        )

    instructions += (
        " User requests and responses follow in execution order. A request applies to its step "
        "and declared descendants through input_from; independent steps do not inherit unrelated "
        "preferences. A later explicit user change along a handoff supersedes the earlier request."
    )
    response_blocks = "\n\n".join(
        f"<step{i}_skill>{skill}</step{i}_skill>\n"
        f"<step{i}_input_from>{step.get('input_from', 'none')}</step{i}_input_from>\n"
        f"<step{i}_user_request>\n{step.get('scenario', '')}\n</step{i}_user_request>\n"
        f"<step{i}_response>\n{response}\n</step{i}_response>"
        for i, (skill, step, response) in enumerate(zip(skills, steps, responses), start=1))

    numbered = "\n".join(f"{i+1}. {q}" for i, q in enumerate(rubric_questions))
    prompt = f"""{instructions}

{response_blocks}

Think step by step about each question. For each question, answer true (YES) or false (NO).

Return your answers as a JSON object with an "answers" array of booleans, one per question in order.

Questions:
{numbered}"""

    answers = _call_judge(prompt, len(rubric_questions), config, debug, label="L5 JUDGE")

    passed = sum(answers[:len(rubric_questions)])
    total = len(rubric_questions)

    return {
        "handoff_quality": passed / total if total else 0.0,
        "questions_passed": passed,
        "questions_total": total,
        "question_answers": answers,
        "questions_asked": rubric_questions,
        "question_ids": [e.get("id") if isinstance(e, dict) else None for e in rubric],
    }


def must_include_alternates(term) -> tuple[str, list[str]]:
    """Normalize one `must_include` entry to (canonical_key, [accepted phrasings]).

    A term is either a plain string, or a list of interchangeable phrasings whose
    FIRST element is the canonical key. Alternates exist because the metric matches
    literal substrings: did_basic_2x2 reported a 95% CI six different ways and still
    scored zero for never writing "confidence interval". Keying on the first element
    keeps results comparable across runs no matter which phrasing matched.

    Raises ValueError on shapes the validator is expected to have rejected already.
    """
    if isinstance(term, str):
        if not term.strip():
            raise ValueError("must_include term is empty")
        return term, [term]
    if isinstance(term, (list, tuple)):
        if not term:
            raise ValueError("must_include alternates list is empty")
        if not all(isinstance(a, str) and a.strip() for a in term):
            raise ValueError(
                f"must_include alternates must all be non-empty strings: {term!r}")
        return term[0], list(term)
    raise ValueError(
        f"must_include term must be a string or a list of strings, got {type(term).__name__}")


def _select_l3_program(response: str, language: str) -> dict:
    """Select the one program whose exact bytes L3 may inspect and execute.

    A stable sentinel lets a response include setup snippets or illustrative
    alternatives without making fence order part of the measurement contract.
    The fallback exists for backwards compatibility, but only when there is
    exactly one fence in the case's declared language.
    """
    wanted = language.lower()
    aliases = {"python": {"python", "py"}, "r": {"r"}}
    accepted = aliases.get(wanted, {wanted})
    fences = []
    for match in re.finditer(r"```([^\n`]*)\n(.*?)```", response, re.DOTALL):
        info = match.group(1).strip()
        fence_language = info.split()[0].lower() if info else ""
        if fence_language not in accepted:
            continue
        body = match.group(2)
        first_nonblank = next(
            (line for line in body.splitlines() if line.strip()), None)
        marked = first_nonblank == "# EVAL_EXECUTABLE"
        fences.append({
            "language": fence_language,
            "body": body,
            "marked": marked,
            "index": len(fences),
        })

    marked = [f for f in fences if f["marked"]]
    if len(marked) == 1:
        return {"program": marked[0]["body"], "error": None,
                "selection": "sentinel", "candidate_count": len(fences)}
    if len(marked) > 1:
        return {"program": None,
                "error": "ambiguous executable program: multiple correct-language "
                         "fences contain # EVAL_EXECUTABLE",
                "selection": "ambiguous", "candidate_count": len(fences)}
    if len(fences) == 1:
        return {"program": fences[0]["body"], "error": None,
                "selection": "single_fallback", "candidate_count": 1}
    if not fences:
        return {"program": None,
                "error": f"no {language} fenced program found",
                "selection": "missing", "candidate_count": 0}
    return {"program": None,
            "error": "ambiguous executable program: multiple unmarked "
                     f"{language} fences",
            "selection": "ambiguous", "candidate_count": len(fences)}


def _score_layer3(response: str, expected: dict, case: dict) -> dict:
    """Score implementation quality — includes code execution."""
    language = case.get("language", "python")
    selected = _select_l3_program(response, language)
    program = selected["program"]

    must_include = expected.get("must_include", [])
    resp_lower = response.lower()
    included = {}
    for term in must_include:
        canonical, alternates = must_include_alternates(term)
        included[canonical] = any(
            alt.lower().replace("_", " ") in resp_lower for alt in alternates)

    # Code-scoped guards apply to exactly the selected bytes. Empty guard sets
    # are not applicable, rather than a synthetic passing measurement.
    code_text = (program or "").lower()
    must_not_include = expected.get("must_not_include", [])
    must_include_code = expected.get("must_include_code", [])
    must_not_results = {t: (t.lower() in code_text) for t in must_not_include}   # True = violation
    code_presence = {t: (t.lower() in code_text) for t in must_include_code}      # False = missing
    att_control = case.get("att_control_group")
    guard_applicable = bool(must_not_include or must_include_code or att_control)
    guard_passed = (
        (not any(must_not_results.values())) and all(code_presence.values())
        if guard_applicable and program is not None else
        (False if guard_applicable else None)
    )

    true_effect = expected.get("true_effect")
    expected_values = expected.get("values") or {}
    execution_mode = case.get("execution_mode", "standard")
    is_exercise = execution_mode == "exercise"
    required_output = case.get("required_output")

    # Nothing-executed must be distinguishable from executed-and-crashed. Leaving this
    # as error=None made a prose-only reply look identical to a failing script, which is
    # exactly how exercise_dgp_iv read as a crash in 4 of 5 runs when in fact no code
    # was ever produced. The default below is overwritten whenever execution happens.
    if program is None:
        _why_not = selected["error"]
    else:
        _why_not = ("no runnable code was executed — the response has code but the case "
                    "declares neither `dataset` nor `expected.code_runs`, so nothing "
                    "selected it to run (case configuration issue, not a skill failure)")
    exec_result = {"ran": False, "error": _why_not, "estimate": None}

    if is_exercise:
        # Exercise mode is a case contract, never inferred from response text.
        if program is not None:
            exec_result = _execute_code(
                program,
                language=language,
                requires=case.get("requires"),
            )
    elif program is not None and (case.get("dataset") or expected.get("code_runs")):
        # Standard L3 case or dataset-free case (e.g., DAG structural code)
        exec_result = _execute_code(
            program,
            language=language,
            dataset_path=case.get("dataset"),
            requires=case.get("requires"),
                att_control=att_control,
        )

    if att_control:
        # Allow a printed ATT rounded to two decimals. A method name in a comment
        # or a matching constant without a successful fit cannot satisfy this guard.
        fitted = exec_result.get("fitted_atts", [])
        reported = exec_result["estimate"]
        guard_passed = guard_passed and reported is not None and any(
            abs(reported - value) <= 0.005 for value in fitted)

    required_output_ok = None
    if required_output == "estimate":
        required_output_ok = exec_result.get("estimate") is not None
        if exec_result["ran"] and not required_output_ok:
            exec_result["ran"] = False
            exec_result["error"] = "required output missing: ESTIMATE:<number>"

    # Check estimation accuracy if ground truth provided (non-exercise cases only).
    # None means the gate does not apply to this case at all; a case that declares a
    # true effect and then reports no estimate has failed it, not skipped it.
    estimate_ok = None
    if not is_exercise and true_effect is not None:
        if exec_result["estimate"] is None:
            estimate_ok = False
        else:
            tolerance = expected.get("tolerance", 1.0)
            estimate_ok = abs(exec_result["estimate"] - true_effect) <= tolerance

    # Named-value accuracy: expected.values maps KEY -> number or
    # KEY -> {value, tol}. Values are parsed from KEY:<float> lines in the
    # executed output. Feeds the existing estimation_accurate metric ONLY when
    # no true_effect is set — the single-true_effect path is untouched.
    values_results = {}
    if expected_values:
        got = exec_result.get("values") or {}
        default_tol = expected.get("values_tolerance", 1e-6)
        for key, spec in expected_values.items():
            if isinstance(spec, dict):
                want, tol = float(spec["value"]), float(spec.get("tol", default_tol))
            else:
                want, tol = float(spec), default_tol
            have = got.get(key)
            values_results[key] = (have is not None) and (abs(have - want) <= tol)
        if true_effect is None:
            estimate_ok = all(values_results.values())

    return {
        "has_code": program is not None,
        "program_selection": selected["selection"],
        "program_selection_error": selected["error"],
        "program_candidate_count": selected["candidate_count"],
        "runs_without_error": exec_result["ran"],
        "execution_error": exec_result["error"],
        "estimate": exec_result["estimate"],
        "estimation_accurate": estimate_ok,
        "diagnostic_coverage": sum(included.values()) / len(included) if included else 1.0,
        "must_include_results": included,
        "guard_passed": guard_passed,
        "guard_applicable": guard_applicable,
        "must_not_include_results": must_not_results,
        "must_include_code_results": code_presence,
        **({"fitted_atts": fitted} if att_control else {}),
        "required_output": required_output,
        "required_output_ok": required_output_ok,
        "values_results": values_results,
    }


def _execute_code(code: str, language: str = "python", dataset_path: str | None = None,
                  requires: list | None = None, att_control: str | None = None) -> dict:
    """Execute generated code in a subprocess and capture results."""
    import tempfile

    result = {"ran": False, "error": None, "estimate": None, "values": {}}

    # Configurable interpreters (default to current behavior).
    py_interp = os.environ.get("EVAL_PYTHON", "python3")
    r_interp = os.environ.get("EVAL_RSCRIPT", "Rscript")

    # Preflight: required packages must import under the chosen interpreter.
    for mod in (requires or []):
        if language == "python":
            chk = subprocess.run([py_interp, "-c", f"import {mod}"],
                                 capture_output=True, text=True)
            interp = py_interp
        else:
            chk = subprocess.run([r_interp, "-e", f"library({mod})"],
                                 capture_output=True, text=True)
            interp = r_interp
        if chk.returncode != 0:
            result["error"] = f"Required package '{mod}' not importable under {interp}"
            return result

    # Prepend dataset loading if dataset provided. Cases declare paths relative to the
    # repo root (`evals/data/...`), but the code runs in a temp cwd, so resolve here.
    if dataset_path:
        abs_dataset = os.path.abspath(os.path.join(_REPO_ROOT, dataset_path))
        if language == "python":
            # Use non-interactive matplotlib backend to prevent plt.show() blocking
            code = f"import matplotlib\nmatplotlib.use('Agg')\nimport pandas as pd\ndf = pd.read_csv({abs_dataset!r})\n" + code
        else:
            code = f'df <- read.csv({abs_dataset!r})\n' + code

    # Suppress R warning escalation — print warnings but don't error
    if language != "python":
        code = 'options(warn = 1)\n' + code

    # Ensure directories for CSV writes exist in temp execution context
    for csv_match in re.findall(r'\.to_csv\(["\'](.+?)["\']\)', code):
        csv_dir = os.path.dirname(csv_match)
        if csv_dir:
            code = f"import os; os.makedirs('{csv_dir}', exist_ok=True)\n" + code
            break  # Only need one makedirs preamble

    suffix = ".py" if language == "python" else ".R"
    cmd = [py_interp] if language == "python" else [r_interp]

    try:
        # Run inside a throwaway directory. Generated code calls savefig("x.png") and
        # to_csv("y.csv") with bare names; inheriting the repo root as cwd littered it
        # with artifacts that then showed up as dirty paths in the sweep fingerprint.
        # The dataset path is resolved to an absolute path above, before the preamble is
        # built, so relative `evals/data/...` declarations survive the cwd change.
        with tempfile.TemporaryDirectory(prefix="eval-exec-") as workdir:
            script = os.path.join(workdir, f"generated{suffix}")
            if att_control:
                # Observe the real estimator inside the disposable Python process.
                att_file = os.path.join(workdir, os.urandom(16).hex())
                code = f"""
from diff_diff import CallawaySantAnna as _EvalCS
import pandas as _eval_pd
_panel = _eval_pd.read_csv({abs_dataset!r}, usecols=["first_treat", "time"])
_last = _panel.first_treat.max()
_required = {{(g, t) for g, t in zip(_panel.first_treat, _panel.time)
             if 0 < g <= t and ({att_control!r} == "never_treated" or t < _last)}}
_eval_fit = _EvalCS.fit
def _record_fit(self, *args, **kwargs):
    result = _eval_fit(self, *args, **kwargs)
    cells = {{(g, t) for g, t in result.group_time_effects if g <= t}}
    if (self.control_group == {att_control!r} and result.overall_att is not None
            and cells == _required and cells):
        with open({att_file!r}, "a") as stream:
            print(float(result.overall_att), file=stream)
    return result
_EvalCS.fit = _record_fit
""" + code
            with open(script, "w") as f:
                f.write(code)
            proc = subprocess.run(
                cmd + [script], capture_output=True, text=True, timeout=180,
                cwd=workdir,
            )
            if att_control and os.path.exists(att_file):
                result["fitted_atts"] = [float(v) for v in Path(att_file).read_text().splitlines()]
        # Extract estimate from output FIRST
        for line in proc.stdout.split("\n"):
            if line.startswith("ESTIMATE:"):
                try:
                    result["estimate"] = float(line.split(":")[1].strip())
                except ValueError:
                    pass

        # Extract all named KEY:<float> outputs (uppercase keys) for
        # expected.values scoring — same convention as the parity runner.
        for m in re.finditer(
                r'^([A-Z][A-Z0-9_]*)\s*:\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*$',
                proc.stdout, re.MULTILINE):
            try:
                result["values"][m.group(1)] = float(m.group(2))
            except ValueError:
                pass

        # Success requires a clean exit, full stop. Previously an estimate printed
        # before a crash counted as a successful run and its stderr was thrown away,
        # so a script that died partway through registered as green.
        result["ran"] = proc.returncode == 0

        if proc.returncode != 0:
            stderr = proc.stderr
            # Strip R package loading messages that obscure real errors
            stderr = re.sub(r'── Attaching.*?── Conflicts.*?\n(?:.*?masks.*?\n)*(?:ℹ.*?\n)*', '', stderr, flags=re.DOTALL)
            stderr = stderr.strip()
            detail = stderr[:500] if stderr else "no error message on stderr"
            got = ("" if result["estimate"] is None
                   else f" (an ESTIMATE was printed before the failure: {result['estimate']})")
            result["error"] = f"exit code {proc.returncode}: {detail}{got}"
        else:
            result["error"] = None
    except subprocess.TimeoutExpired:
        result["error"] = "Execution timed out (180s)"
    except Exception as e:
        result["error"] = str(e)

    return result


def _method_recommended(method: str, text: str) -> bool:
    """Check if a method appears to be recommended (not just mentioned)."""
    recommend_patterns = [
        f"recommend {method}",
        f"suggest {method}",
        f"use {method}",
        f"{method} would work",
        f"{method} is appropriate",
    ]
    return any(p in text for p in recommend_patterns)
