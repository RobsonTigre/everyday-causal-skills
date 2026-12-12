# Eval harness — environment setup

The harness executes the code the skills generate. That means results depend on the
Python interpreter and the exact package versions installed, so the environment is
part of what a verdict measures. This file is tracked precisely because that
information cannot live in `docs/` (gitignored) or `evals/config.yaml` (gitignored).

## Interpreter

**Python 3.12.13**, verified as the version under which every declared eval
dependency resolves and imports — including `econml`, `dowhy`, `mcf`, `scpi-pkg`,
`pycausalimpact` and `pycausalarima`. 3.13 and 3.14 are the documented fallbacks if a
future dependency loses 3.12 wheels; `pycausalarima` requires ≥ 3.10 in any case.

## What a measurement needs

Release sweeps use `claude -p`, so **a sweep requires an authenticated Claude
CLI account on this machine** and bills to that account. A live measurement needs a
model call. The harness never starts an interactive login.

Being logged out is not a quality result. Preflight refuses to dispatch, exits **3**,
and says so: *0 cases were measured. This is NOT a FAIL and NOT a PASS.* The ledger is
still written, so once you log in you resume with `--resume` instead of starting over.

This dependency is recorded in every ledger and verdict as `backend: cli`. That field
exists because the harness previously relied on the login without naming it anywhere,
which is why a credential problem used to surface as an unexplained `claude -p exited
1`. A ledger written before the field existed stays readable and can still be
recompiled, but cannot be resumed.

`backend: cli` is the only implemented value; a config asking for anything else is
refused rather than quietly served by the CLI. An Anthropic-API backend was
deliberately not built — it would have to reimplement the tool sandbox the CLI gives
`run_case_cli` (Read/Glob/Grep over a workspace with `templates/` and `references/`
linked in), and a version that skipped that would silently measure a different
environment: the model reports the template missing and improvises code instead, with
no error anywhere in its response.

## Setup

```bash
python3.12 -m venv .venv          # .venv/ is gitignored
.venv/bin/pip install -e ".[evals,dev]"
```

The `evals` extra pulls in the `parity` extra, so one install covers both the parity
recipes and everything the shipped templates import. It is anchored on the book's
`requirements.txt` (`Desktop/everyday-ci/requirements.txt`), because the templates
ship code the book runs and the two must not drift.

## Offline baseline

Run from the repository root with the interpreter set up above. The R execution
tests also need `Rscript` and the R packages declared by the cases they run,
including `CausalArima`, `CausalImpact`, and `zoo` for the time-series cases.

```bash
EVAL_PYTHON="$PWD/.venv/bin/python" .venv/bin/python -m pytest -q -p no:cacheprovider \
  --tb=line evals --ignore=evals/results
.venv/bin/python evals/validate_cases.py      # case schema
.venv/bin/python evals/parity/run_parity.py --all
.venv/bin/python evals/repo_doctor.py         # repository governance audit
```

Compare test IDs and failure causes before and after a change using the same
checkout setup. Keep any missing-dependency failures visible in the comparison.
The workspace tests check that a local child process receives the expected files.
Actual model discovery and reads require tool events from a live diagnostic.

## Measuring cases

Point the harness at this interpreter with `EVAL_PYTHON`, which `scorer.py` already
honours:

```bash
EVAL_PYTHON="$PWD/.venv/bin/python" .venv/bin/python -u evals/sweep.py ...
```

For a release sweep, preserve the complete release command and let failures
propagate:

```bash
EVAL_PYTHON="$PWD/.venv/bin/python" .venv/bin/python -u evals/sweep.py \
  --runs 5 --workers 3 --config evals/config.release.yaml \
  --release-verdict vX.Y.Z
```

Avoid piping this command through `tee`, because a default shell pipeline can
hide the sweep's nonzero exit status. If a transcript is required, enable
`set -o pipefail` in the shell before piping to `tee`.

## Codex IV pilot

From the repository root, freeze the clean IV case into a new local directory.

```bash
.venv/bin/python evals/codex_pilot.py prepare sandbox/codex-iv-pilot
```

Preparation uses no model calls. Review every file listed by `manifest.json`,
including `answer_prompt.txt`, `case.json`, `judge_prompt_template.txt`,
`judge_schema.json`, and the five staged assets. The command prints the manifest's
SHA-256 for approval. The answer prompt includes a fixture sample and requests
template discovery and direct reads. The judge receives the generated answer and
the existing Layer 4 rubric in a separate session.

For a pilot that measures actual computation, add `--execute-analysis` to the
`prepare` command and use a new bundle directory. Review `assets/iv_strong.csv`
along with the revised prompt. The manifest binds the complete CSV. The answer
session reads it as `iv_strong.csv` and runs `/usr/bin/python3 -B -` with the
standard library. The shell stays read-only with networking disabled. The judge
receives the answer and existing rubric in a separate workspace.

On Linux with system Bubblewrap installed, create a private Codex profile and
sign in with ChatGPT. Set `pilot_codex` to the native executable. The `preflight`
command checks the exact bundle, local sign-in, both network-disabled prompt
previews, and shell permissions. It makes no model calls and creates no `run/`
directory.

```bash
pilot_codex=/path/to/native/codex
pilot_profile=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/codex-iv.XXXXXX")
CODEX_HOME="$pilot_profile" "$pilot_codex" login -c 'cli_auth_credentials_store="file"'
CODEX_HOME="$pilot_profile" .venv/bin/python evals/codex_pilot.py preflight sandbox/codex-iv-pilot \
  --approved-manifest APPROVED_MANIFEST_SHA256 \
  --codex-bin "$pilot_codex"
```

After approving the exact OpenAI bundle, run the same command with `run` in
place of `preflight`. `run` repeats the preflight before starting either session.
Use a profile without global instructions, user configuration, an OpenAI API
key, or a provider URL override.

The Git-ignored bundle holds local evidence under `run/`. `result.json` records
the manifest and harness hashes, distinct thread IDs, rubric answers, and tool
evidence. Read evidence requires the approved file contents. For the execution
variant, the tool output must match the row count and three independently
calculated estimates within `1e-8` absolute or relative tolerance. Each check is
recorded as `verified`, `failed`, or `absent` alongside the rubric score. The raw
answer remains available if grading fails. Release sweeps use their existing
backend and do not consume pilot results.

## The `causalimpact` trap

Two different PyPI distributions install a module named `causalimpact`:

| | `causalimpact` (Senouci) | `pycausalimpact` (Fuks) — **ours** |
|---|---|---|
| needs explicit `.run()` | yes | no, constructor runs |
| `summary_data` | absent | present (no `p` row; use `ci.p_value`) |
| effect bound labels | inverted at source | correct |
| `plot()` | — | `(panels, figsize)`, accepts no `ax` |

Because `from causalimpact import CausalImpact` works under both, installing the wrong
one fails only when an accessor is touched — and reads like a template bug. Install
**`pycausalimpact`**. `evals/test_env_deps.py` locks this down: it checks that every
template's declared pip-name really provides the import-name beside it, and asserts
specifically that `causalimpact` resolves to `pycausalimpact`.

R's `CausalImpact` (Google/Brodersen) is a separate, correct implementation and is
unaffected by any of the above.

## Offline advisory feasibility report

Before requesting approval for a paid quality evaluation, generate this report
from the repository root with the Python interpreter used for the eval environment:

```bash
python evals/feasibility_report.py > /tmp/eval-feasibility-report.txt
```

This separate command makes no model calls, executes no analysis, and changes no
cases, scores, selection, warnings, or release gates. Review its findings with the
paid-run approval packet; generating it does not authorize or start an evaluation.
It inventories all 37 Layer 4 single-response quality cases. The other 150 cases
are outside its initial assessment and remain available to their existing runners.

The report quotes supported demands for new computation or actual file creation
against the tool grant in `run_case_cli`. It considers prompt-provided numerical
results, appended case references, explicitly named files under the tool-readable
`references/` and `templates/` directories, and staged textual artifact inputs.
It respects unexecuted-code and deferred-rendering fallbacks. A dataset declaration
is not evidence that the full dataset is tool-readable: the runner injects a sample
and column types, while its workspace excludes `evals/`.

These are conservative checks for explicit wording, not an understanding of
arbitrary prose, indirect references, binary artifacts, or scientific correctness.
Ambiguous outputs and possible supplied results receive uncertainty notes. No
finding certifies feasibility, correctness, or a passing answer. Conversation-stage
checks are described below.

Exit status `0` means reporting completed, including when advisory findings exist.
Status `2` means an operational problem prevented a reliable report, such as a
missing case/asset or a changed runner tool/workspace contract. The command prints
that error to stderr instead of emitting a partial success report. For controlled
repo-shaped inputs, use `--repo-root PATH`; the supplied root must also contain
`evals/runner.py` so the report can inspect the actual tool grant.


### Conversation-stage checks

The report also reviews conversation-stage requirements. It compares explicit
final/completed-output grading wording with instructions
to wait for a user's answer. A suspected stage conflict requires a linked output,
a named input, and explicit evidence that the input is still missing. The finding
quotes the grading expectation, pause instruction, and missing-input evidence.
Headings and question lists alone do not establish a conflict.

These checks consider the prompt, skill, appended references, readable references
named by the prompt or skill, and staged textual artifacts. Supplied answers can
satisfy intake questions. Explicit report-now direct mode and unavailable-audience
bounded-draft fallbacks are supported; unrelated plotting fallbacks do not remove
an intake pause. Contradictory answers, conditional waits, unspecified inputs, or
unclear links to the graded output receive uncertainty notes rather than a verdict.

This remains a bounded English heuristic. Named input cues currently cover audience,
language, outcome, treatment, and method; downstream cues cover explicit final or
completed reports, analyses, plans, estimates, verdicts, recommendations, outputs,
and all nine sections. Other wording and more complex mode conditions may be missed
or need human interpretation. Quotes from decoded inline, quoted, or folded prompt
scalars point to the scalar's source line; literal block prompts and readable text
use content-line locations. No warning count establishes semantic coverage or
certifies that a case can pass. The advisory status and paid-run approval workflow
above are unchanged.
