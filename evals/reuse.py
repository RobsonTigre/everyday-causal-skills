"""Offline certification planning against explicitly trusted Codex ledgers."""
import hashlib
import json
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import codex_backend
import codex_files
import runner
import scorer
import sweep


def _inputs(history, ledger, config):
    """Verify the historical measurement code and cases without importing old code."""
    old, new = history["fingerprint"], ledger["fingerprint"]
    if history["runs_per_case"] != 5 or history["backend"] != "codex-cli":
        raise ValueError("requires five Codex runs")
    if history["thresholds"] != config["thresholds"]:
        raise ValueError("thresholds changed")
    for key in ("backend", "model", "model_alias_invoked", "judge_model", "reasoning_effort",
                "codex_cli", "codex_catalog_sha256", "codex_tool_policy_sha256",
                "python", "interpreters", "dependencies"):
        if not new[key] or new[key] == "unknown" or old[key] != new[key]:
            raise ValueError(f"{key} differs or is unknown")
    if ("unknown" in new["interpreters"].values()
            or any("error" in packages for packages in new["dependencies"].values())):
        raise ValueError("runtime probe failed")
    if not re.fullmatch("[0-9a-f]{40}", old["commit"]):
        raise ValueError("missing source revision")

    def blob(path):
        return subprocess.check_output(["git", "show", f"{old['commit']}:{path}"], stderr=subprocess.PIPE)

    if (old["config_path"] != sweep.RELEASE_CONFIG
            or not re.fullmatch("[0-9a-f]{64}", old["content_sha256"])
            or not isinstance(old["dirty_paths"], list)
            or any(not isinstance(path, str) or not path for path in old["dirty_paths"])
            or any(path in (sweep.RELEASE_CONFIG, sweep.RELEASE_CONFIG[1:]) for path in old["dirty_paths"])
            or blob(sweep.RELEASE_CONFIG) != Path(sweep.RELEASE_CONFIG).read_bytes()):
        raise ValueError("cannot verify release inputs")
    files = sweep._git("ls-tree", "--name-only", old["commit"] + ":evals").splitlines()
    harness = hashlib.sha256()
    for name in (*sweep._HARNESS_FILES, *sweep._CODEX_HARNESS_FILES):
        if name not in files and name in ("reuse.py", "release_budget.py"):
            continue
        path = Path("evals", name)
        data = blob(path)
        harness.update(data)
        if name not in ("sweep.py", "reuse.py", "release_budget.py") and data != path.read_bytes():
            raise ValueError(f"measurement code changed: {name}")
    if harness.hexdigest() != old["harness_sha256"]:
        raise ValueError("cannot verify historical harness")
    paths = sorted(entry["path"] for entry in history["cases"].values())
    if len(paths) != old["case_count"]:
        raise ValueError("incomplete source suite")
    cases = hashlib.sha256()
    changed = set()
    with tempfile.TemporaryDirectory() as directory:
        originals = []
        for path in paths:
            if not re.fullmatch(r"evals/cases/layer[0-5]/[\w-]+\.yaml", path):
                raise ValueError("invalid case path")
            data = blob(path)
            cases.update(data)
            original = Path(directory, path)
            original.parent.mkdir(parents=True, exist_ok=True)
            original.write_bytes(data)
            originals.append(original)
            if not Path(path).is_file() or data != Path(path).read_bytes():
                changed.add(path)
        if cases.hexdigest() != old["cases_sha256"]:
            raise ValueError("cannot verify historical cases")
        if sweep._gate_digest(config, originals) != old["gate_sha256"]:
            raise ValueError("grading contract changed")
    tracked = sweep._git("ls-tree", "-r", "--name-only", old["commit"], "--",
                         "evals/data", "evals/fixtures").splitlines()
    for path in tracked:
        if not Path(path).is_file() or blob(path) != Path(path).read_bytes():
            changed.add(path)
    return changed, set(tracked)


def _duration(call):
    """Check the same evidence for fresh checkpoints and historical turns."""
    requests = call["requests"]
    thread, turn = call["thread_id"], call["turn_id"]
    events = call["events"]
    last, = [e["params"] for e in events if e.get("method") == "turn/completed"]
    completed = last["turn"]
    final, = [e["params"] for e in events if e.get("method") == "item/completed"
              and e["params"]["item"].get("phase") == "final_answer"]
    usage = [e["params"] for e in events if e.get("method") == "thread/tokenUsage/updated"][-1]
    total = usage["tokenUsage"]["total"]
    counts = {"input_tokens": total["inputTokens"], "output_tokens": total["outputTokens"]}
    if (requests[2]["method"] != "thread/start" or requests[2]["params"]["ephemeral"] is not True
            or requests[3]["method"] != "turn/start" or requests[3]["params"]["threadId"] != thread
            or any(p["threadId"] != thread or p["turnId"] != turn for p in (final, usage))
            or last["threadId"] != thread or completed["id"] != turn or completed["status"] != "completed"
            or completed.get("error") or not call["text"].strip()
            or final["item"]["type"] != "agentMessage" or final["item"]["text"] != call["text"]
            or [i for i in completed["items"] if i.get("phase") == "final_answer"] != [final["item"]]
            or any(type(n) is not int or n < 0 for n in counts.values()) or counts != call["usage"]):
        raise ValueError(f"{call['label']} has incomplete turn evidence")
    return completed.get("durationMs")


def validate_runs(runs):
    """Require independent calls, even for a partially checkpointed case."""
    times = []
    threads, turns = set(), set()
    for record in runs:
        calls = [c for c in record["codex_calls"] if not c.get("invalid")]
        if record.get("invalid") or not record["scores"] or not calls:
            raise ValueError("invalid measurement")
        for call in calls:
            for seen, key in ((threads, "thread_id"), (turns, "turn_id")):
                identity = call[key]
                if not isinstance(identity, str) or not identity or identity in seen:
                    raise ValueError(f"duplicate or missing {key}")
                seen.add(identity)
            times.append(_duration(call))
    if len(runs) == 5 and all(type(ms) is int and ms > 0 for ms in times):
        return sum(times) / 5000


def _replay(case, config, record, fingerprint):
    calls = [call for call in record["codex_calls"] if not call.get("invalid")]
    pending = iter(calls)

    def offline(prompt, *, model, effort, system, cwd, tools, schema, **_):
        call = next(pending)
        requests = call["requests"]
        thread = requests[2]["params"]
        turn = requests[3]["params"]
        if (turn["input"] != [{"type": "text", "text": prompt}] or
                thread["baseInstructions"] != system or turn.get("outputSchema") != schema):
            raise ValueError(f"{call['label']} prompt or rubric changed")
        if (call["model"] != model or thread["model"] != model or turn["model"] != model
                or turn["effort"] != effort or call["provider"] != "openai"
                or call["catalog_sha256"] != fingerprint["codex_catalog_sha256"]
                or call["tool_policy_sha256"] != fingerprint["codex_tool_policy_sha256"]
                or call["codex_cli_version"] != fingerprint["codex_cli"]
                or thread["dynamicTools"] != (codex_files.TOOL_DEFINITIONS if tools else [])):
            raise ValueError(f"{call['label']} model, effort or tools changed")
        callbacks = [e for e in call["events"] if e.get("method") == "item/tool/call"]
        responses = requests[4:]
        if len(callbacks) != len(responses) or (callbacks and not tools):
            raise ValueError("incomplete file evidence")
        for event, response in zip(callbacks, responses):
            params = event["params"]
            workspace = Path(cwd)
            roots = tuple(workspace / name for name in runner._SANDBOX_LINK_DIRS)
            result = codex_files.call_tool(params["tool"], params["arguments"], workspace, roots)
            if not result["success"] or response != {"id": event["id"], "result": result}:
                raise ValueError(f"{params['tool']} result changed for {params['arguments']}")
        return {key: value for key, value in call.items() if key != "label"}

    if config.get("backend") != "codex-cli":
        raise ValueError("offline replay requires Codex")
    run = {0: runner.run_case_l0, 5: runner.run_case_l5_cli}.get(case["layer"], runner.run_case_cli)
    options = {**config, "judge": {**config["judge"], "max_attempts": 1}, "_codex_calls": []}
    # Replay only during single-threaded planning. Never execute a saved program.
    score = runner.score_response
    if case["layer"] == 3:
        def score(case, response, *_args, **_kwargs):
            saved = record["scores"]
            execution = {"ran": saved["runs_without_error"], "error": saved["execution_error"],
                         "estimate": saved["estimate"], "fitted_atts": saved.get("fitted_atts", [])}
            if execution["ran"] is not (execution["error"] is None):
                raise ValueError("inconsistent execution outcome")
            expected = case["expected"]
            with patch.object(scorer, "_execute_code", return_value=execution):
                checked = scorer._score_layer3(response, expected, case)
            if expected.get("values") and checked["has_code"]:
                # The ledger stores per-value checks, not the underlying printed values.
                values = saved["values_results"]
                if values.keys() != expected["values"].keys() or any(type(v) is not bool for v in values.values()):
                    raise ValueError("incomplete named-value evidence")
                checked["values_results"] = values
                if expected.get("true_effect") is None:
                    checked["estimation_accurate"] = all(values.values())
            return checked
    with patch.object(codex_backend, "invoke", offline), patch.object(runner, "score_response", score):
        result, = run(case, options, 1)
    if result.get("invalid"):
        raise ValueError(result["error"])
    if result["codex_calls"] != calls or any(result[key] != record[key] for key in result
                                             if key not in ("run", "codex_calls")):
        raise ValueError("saved calls, answers or scores disagree")


def _verify(saved, runs, target, config, source, changed, tracked, fingerprint):
    if saved["path"] in changed or saved["path"] != target["path"] or saved["layer"] != target["layer"]:
        raise ValueError("case definition changed")
    case = runner.load_case(target["path"])
    for path in (case.get("dataset"), case.get("artifact_fixture", {}).get("source")):
        if not path:
            continue
        assets = {name for name in tracked if name == path or name.startswith(path + "/")}
        current = {str(p) for p in Path(path).rglob("*") if p.is_file()} if Path(path).is_dir() else {path}
        if not assets or assets != current:
            raise ValueError(f"missing or changed assets: {path}")
        for name in assets:
            if name in changed or any(name.startswith(p) or name[1:].startswith(p) for p in fingerprint["dirty_paths"]):
                raise ValueError(f"data or fixture changed: {name}")
    entry = saved.copy()
    del entry["slots"]
    case = runner.inject_schema(case)
    for record in runs:
        _replay(case, config, record, fingerprint)
    aggregate = runner.aggregate(runs, case)
    entry.update(aggregate=aggregate, verdict=runner.case_gate(case, aggregate, config["thresholds"]))
    return {"reason": "verified", "entry": entry, "source": source}


def plan(ledger, config, sources):
    """Assess reviewed sources oldest first, keeping only compact case summaries."""
    decisions = {name: {"reason": "no reviewed evidence", "seconds": None}
                 for name in ledger["cases"]}
    previous = None
    for path, sha in sources:
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError(f"evidence digest mismatch: {path}")
        history = json.loads(data)
        del data
        try:
            started = datetime.fromisoformat(history["started"])
            source = {"sweep_id": history["sweep_id"], "sha256": sha,
                      "commit": history["fingerprint"]["commit"]}
            if not isinstance(history["cases"], dict) or not source["sweep_id"]:
                raise ValueError("invalid source")
            if previous is not None and started <= previous:
                raise ValueError("source ledgers must be in strictly increasing time order")
        except (KeyError, TypeError) as error:
            raise ValueError(f"malformed source ledger: {path}") from error
        previous = started
        try:
            changed, tracked = _inputs(history, ledger, config)
            problem = None
        except (KeyError, TypeError, ValueError, AttributeError, OSError, subprocess.CalledProcessError) as error:
            problem = str(error)
        for name in decisions.keys() & history["cases"].keys():
            saved = history["cases"][name]
            decision = {"seconds": None}
            try:
                if "source" in saved:
                    original = decisions[name]
                    if "entry" in original and saved == dict(original["entry"], source=original["source"]):
                        continue
                    raise ValueError("missing or inconsistent original source")
                slots = saved["slots"]
                runs = [slot["result"] for slot in slots if slot["status"] == "done"]
                if (saved["status"] != "done" or len(slots) != 5 or len(runs) != 5
                        or saved["runs_valid"] != 5 or saved["runs_total"] != 5):
                    raise ValueError("incomplete five-run evidence")
                decision["seconds"] = validate_runs(runs)
                if problem:
                    raise ValueError(problem)
                decision.update(_verify(saved, runs, ledger["cases"][name], config, source,
                                        changed, tracked, history["fingerprint"]))
            except (KeyError, TypeError, ValueError, AttributeError, IndexError) as error:
                if decisions[name].get("entry", {}).get("verdict") == "FAIL":
                    continue  # Only a verified later measurement resolves a failure.
                decision["reason"] = f"unverified evidence: {error}"
            decisions[name] = decision
    return decisions
