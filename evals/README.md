# Eval harness — environment setup

The harness executes the code the skills generate. That means results depend on the
Python interpreter and the exact package versions installed, so the environment is
part of what a verdict measures. This file is tracked precisely because that
information cannot live in `docs/` (gitignored) or `evals/config.yaml` (gitignored).

## Interpreter

**Python 3.12.14** is the verified offline evaluation interpreter. The evals extra
pins DoWhy 0.12, NetworkX 3.4.2 and pydot 1.4.2, verified through real DOT-based
causal identification. DoWhy 0.12 requires Python < 3.13, so Python 3.13 and 3.14
need a separately verified dependency set before use. `pycausalarima` requires ≥ 3.10.

## What a measurement needs

Release sweeps use **Codex CLI 0.177.1 signed in with ChatGPT** for both answers and
grading. The tracked `evals/config.release.yaml` selects `backend: codex-cli`, model
`gpt-6.1-sol` and reasoning effort `high` for both roles. This uses the ChatGPT account's
Codex allowance, not API-key billing. Availability, rate limits and elapsed time still
need a live diagnostic. The harness never starts an interactive login or changes provider.

```bash
codex --version
codex login status
codex login                 # only if status does not report ChatGPT login
```

The transport uses a private temporary configuration with no personal instructions,
skills or MCP servers. It links the existing file-backed `auth.json` and `auth.lock`
so Codex handles normal account refresh; tokens are not copied into evaluation artifacts.
Inherited API/provider/base-URL overrides are refused. Generation gets only host-executed
`Read`, `Glob` and `Grep`, confined to the case workspace and linked templates/references.
Judges and canaries get no tools. Generated Layer 3 analysis still runs locally through
the existing scorer. Every answer and judgment uses a fresh ephemeral thread; raw
protocol events, tool calls, IDs and cumulative tokens are saved in each run's
`codex_calls`. A malformed/incomplete turn or unsupported tool is unmeasured.

Each Codex case run gets a private workspace shared by its generation steps.
It contains linked templates and references, declared fixtures and a private
`docs/causal-plans` directory. A search there can return no matches when a case
supplies no plan. The nine older two-step Layer 5 workflows previously exposed
checkout files, including prior results. Their historical scores were measured
under different conditions. The legacy CLI retains its two-step checkout behavior.

Declared Layer 5 handoffs carry ancestor user requests and actual responses in
order, ending with the current request. A later explicit user change supersedes
earlier instructions along that handoff. Independent steps receive only their own
declared input; unrelated responses and grading metadata are not added to generation.
The judge receives every step's request, declared dependency and response in order.

Layer 5 rubrics retain bare question strings for historical average-quality checks.
An entry with `{id, question, required}` uses the same stable question schema as
Layers 2 and 4. The supplied-result `workflow_auditor_to_report` keeps its original
five questions and adds the required `requested_language` question. Every valid run
must pass each required Layer 5 question independently of the existing quality mean.
A measured false answer means FAIL; absent, incomplete, incompatible or contradictory
question evidence means UNMEASURED. Per-run answers, question texts and IDs are stored;
the aggregate and verdict show each question's result over all valid runs.

Changed source and case contents invalidate resume through the existing measurement
fingerprint. Layer 5 question IDs and required flags also enter the gate fingerprint.
Recompiling old aggregate-only evidence against the new required question cannot
produce a current PASS. Archived verdicts remain historical records, and a local
recompile cannot produce release evidence. Only verified five-run cases can carry over between candidates.

Being logged out is not a quality result. Codex account/configuration checks exit **3**
before creating a new measurement directory. If a later preflight fails, an existing
ledger can be resumed only while its full fingerprint still matches. Backend, explicit
models, effort, CLI, frozen catalogue and tool policy are measurement provenance.
**Start a fresh Codex sweep; do not resume the old Claude ledger.** Preserve old results
as historical evidence. Changed code needs a newly committed, clean release candidate.

Legacy `backend: cli` configurations still use Claude; an absent backend retains that
legacy behavior. Claude login is unnecessary for a Codex sweep. Old results remain
readable and can be recompiled locally without account access. Unsupported backends
are refused. The separate IV pilot below is not the full release runner.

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
including `CausalArima`, `forecast`, `CausalImpact`, `zoo`, `strucchange` and `tseries` for time series.
The Python diagnostics use `ruptures` from the evals extra. Sweeps check imports
and R namespaces for the selected execution cases before live calls.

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
Fake-protocol tests verify dispatch and error handling. A local synthetic provider can
check the installed binary's effective tool inventory without a model call; actual
model discovery and reads still require tool events from an approved live diagnostic.

## Measuring cases

Point the harness at this interpreter with `EVAL_PYTHON`, which `scorer.py` already
honours:

```bash
EVAL_PYTHON="$PWD/.venv/bin/python" .venv/bin/python -u evals/sweep.py ...
```

### Certifying a release

1. Freeze a clean candidate. Review the complete relevant history, including failures
   and follow-ups. Put one SHA-256 digest, two spaces and a ledger path per line in
   an inventory, oldest sweep first. Relative paths start at the inventory directory.
   Keep the original ledgers and Git revisions available, including the original
   source of each previously reused case. Review the inventory independently and
   store its approved SHA-256 separately. A local checksum alone proves neither
   authorship nor completeness. Never select only passing ledgers.

2. Preview from the repository root. Set `INVENTORY` to that inventory file.

```bash
export EVAL_PYTHON="$PWD/.venv/bin/python"
"$EVAL_PYTHON" -u evals/sweep.py --plan --workers 3 \
  --config evals/config.release.yaml --evidence "$INVENTORY"
```

The preview uses local version probes and saved Codex calls. It runs no models or
saved programs and writes no sweep. A dirty preview is provisional. Review each
`REUSE`, `FRESH` and `BLOCK` line. Reuse requires all five valid runs together,
matching measurement inputs and the current gates. A verified failure stops
dispatch. Uncertain cases require five new runs. Replay cannot detect unreported
provider changes or independently validate the original execution of generated code.

3. After authorization, set `APPROVED_SHA256` to the independently reviewed
   inventory digest and replace `vX.Y.Z` with the release version.

```bash
"$EVAL_PYTHON" -u evals/sweep.py --runs 5 --workers 3 \
  --config evals/config.release.yaml --release-verdict vX.Y.Z \
  --evidence "$INVENTORY" --approve-evidence "$APPROVED_SHA256"
```

Each invocation has a two-hour dispatch window with ten seconds reserved for shutdown.
The estimate schedules the longest pending cases first using recorded turn times
and adds 15% overhead. Retries, rate limits, code execution and local checks can take
longer. Unknown or excessive estimates stop before model calls. An explicitly
authorized `--override-budget` records the exception and keeps the deadline.
For an all-fresh audit, omit both evidence flags and authorize that exception
because duration is unknown.

4. On a budget pause (exit 2), keep the whole sweep directory. Add
   `--resume evals/results/sweep-…/ledger.json` to the preview and then to the
   authorized release command for another window. Use the same candidate,
   inventory and environment. Resume checks the fingerprint, imported results
   and fresh slot files, and estimates only remaining work.

Only a complete PASS writes release verdicts and history. Inspect the local
sweep directory for failures or missing measurements. The verdict lists each
case's origin and reason, plus the source commit, sweep and digest for reused cases.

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
specifically that `causalimpact` resolves to `pycausalimpact`. Use the evals extra’s
`statsmodels==0.14.6` pin. Version 0.15 rejects the `alpha` argument that
`pycausalimpact` passes during forecasting, even though imports succeed.

R's `CausalImpact` (Google/Brodersen) is a separate, correct implementation and is
unaffected by any of the above.

## Offline advisory feasibility report

Before requesting approval for a subscription-backed quality evaluation, generate this report
from the repository root with the Python interpreter used for the eval environment:

```bash
python evals/feasibility_report.py > /tmp/eval-feasibility-report.txt
```

This separate command makes no model calls, executes no analysis, and changes no
cases, scores, selection, warnings, or release gates. Review its findings with the
live-run approval packet; generating it does not authorize or start an evaluation.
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
