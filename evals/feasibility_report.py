"""Offline, advisory inspection of single-response quality evaluation requirements."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

import yaml


def tool_evidence(root: Path) -> str:
    path = root / "evals/runner.py"
    text = path.read_text()
    tree = ast.parse(text)
    links = [node for node in tree.body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == "_SANDBOX_LINK_DIRS" for target in node.targets)]
    if len(links) != 1 or ast.literal_eval(links[0].value) != ("templates", "references"):
        raise ValueError("run_case_cli readable workspace changed; review report assumptions")
    workspace = (f"\n  Readable workspace — evals/runner.py:{links[0].lineno}\n> "
                 + text.splitlines()[links[0].lineno - 1].strip())
    release = root / "evals/config.release.yaml"
    if release.is_file():
        config = yaml.safe_load(release.read_text())
        if not isinstance(config, dict) or config.get("backend", "cli") not in ("cli", "codex-cli"):
            raise ValueError("cannot establish selected release backend; review report assumptions")
        if config.get("backend") == "codex-cli":
            return codex_tool_evidence(root, config) + workspace
    functions = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "run_case_cli"]
    if len(functions) != 1:
        raise ValueError("cannot establish run_case_cli tool grant")
    function = functions[0]
    grants = []
    for node in ast.walk(function):
        if isinstance(node, ast.List):
            for index, item in enumerate(node.elts[:-1]):
                if isinstance(item, ast.Constant) and item.value == "--tools":
                    grant = node.elts[index + 1]
                    if not isinstance(grant, ast.Constant) or grant.value != "Read,Glob,Grep":
                        raise ValueError("run_case_cli tool grant changed; review report assumptions")
                    grants.append(f"evals/runner.py:{item.lineno}\n> {text.splitlines()[item.lineno - 1].strip()}")
    if len(grants) != 1:
        raise ValueError("cannot establish run_case_cli tool grant")
    return grants[0] + workspace


def codex_tool_evidence(root: Path, config: dict) -> str:
    path = root / "evals/codex_files.py"
    text = path.read_text()
    definitions = [node for node in ast.parse(text).body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "TOOL_DEFINITIONS"
                           for target in node.targets)]
    if len(definitions) != 1:
        raise ValueError("cannot establish Codex tool grant; review report assumptions")
    grant = ast.literal_eval(definitions[0].value)
    if (not isinstance(grant, list) or len(grant) != 3
            or any(not isinstance(tool, dict) or tool.get("type") != "function"
                   or not isinstance(tool.get("inputSchema"), dict)
                   or tool["inputSchema"].get("additionalProperties") is not False for tool in grant)
            or [tool.get("name") for tool in grant] != ["Read", "Glob", "Grep"]):
        raise ValueError("Codex tool grant changed; review report assumptions")
    release = root / "evals/config.release.yaml"
    config_nodes = dict(source_fields(yaml.compose(release.read_text(), Loader=yaml.SafeLoader)))
    backend_line = config_nodes[("backend",)].start_mark.line + 1
    evidence = [f"evals/config.release.yaml:{backend_line}\n> " + release.read_text().splitlines()[backend_line - 1],
                "  Codex read/search-only grant (declared; runtime inventory requires separate proof):"]
    evidence.extend(f"evals/codex_files.py:{node.lineno}\n> {text.splitlines()[node.lineno - 1].strip()}"
                    for node in definitions[0].value.elts)
    catalog = root / "evals/codex_models.json"
    catalog_text = catalog.read_text()
    models = json.loads(catalog_text)["models"]
    selected = [(index, entry) for index, entry in enumerate(models) if entry["slug"] == config.get("model")]
    if len(selected) != 1:
        raise ValueError("cannot establish selected Codex catalogue entry; review report assumptions")
    index, entry = selected[0]
    disabled = {"shell_type": "disabled", "apply_patch_tool_type": None,
                "experimental_supported_tools": [], "supports_search_tool": False,
                "tool_mode": "direct", "multi_agent_version": "disabled"}
    catalog_tree = yaml.compose(catalog_text, Loader=yaml.SafeLoader)
    model_nodes = next(value for key, value in catalog_tree.value if key.value == "models")
    catalog_nodes = {key.value: value for key, value in model_nodes.value[index].value}
    for key, value in disabled.items():
        if key not in entry or type(entry[key]) is not type(value) or entry[key] != value:
            raise ValueError("Codex catalogue tool capabilities changed; review report assumptions")
        line = catalog_nodes[key].start_mark.line + 1
        evidence.append(f"  Restricted catalogue — evals/codex_models.json:{line}\n> "
                        + catalog_text.splitlines()[line - 1].strip())
    return "\n".join(evidence)


def source_fields(node, prefix=()):
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            yield from source_fields(value, (*prefix, key.value))
    elif isinstance(node, yaml.SequenceNode):
        for index, value in enumerate(node.value):
            yield from source_fields(value, (*prefix, index))
    else:
        yield prefix, node


def requirements(path: Path, case: dict):
    nodes = dict(source_fields(yaml.compose(path.read_text(), Loader=yaml.SafeLoader)))
    yield "user_message", case["user_message"], nodes[("user_message",)].start_mark.line + 1
    for dimension, entries in case.get("rubric", {}).items():
        for index, entry in enumerate(entries):
            key = ("rubric", dimension, index, "question") if isinstance(entry, dict) else ("rubric", dimension, index)
            text = entry["question"] if isinstance(entry, dict) else entry
            identity = entry["id"] if isinstance(entry, dict) else str(index + 1)
            yield f"rubric.{dimension}/{identity}", text, nodes[key].start_mark.line + 1


def supplied_inputs(root: Path, path: Path, case: dict):
    nodes = dict(source_fields(yaml.compose(path.read_text(), Loader=yaml.SafeLoader)))
    prompt = nodes[("user_message",)]
    literal = prompt.style == "|"
    sources = [(f"prompt — {path.relative_to(root)}", case["user_message"],
                prompt.start_mark.line + 1 + int(literal), int(literal))]
    files = {}
    for reference in case.get("references", []):
        files[root / reference] = "appended reference"
    # Only these directories are linked into run_case_cli's workspace.
    for reference in re.findall(r"(?:references|templates)/[\w./-]+\.(?:md|txt|csv|json)\b", case["user_message"]):
        files.setdefault(root / reference, "tool-readable")
    fixture = case.get("artifact_fixture")
    if case.get("input_mode") == "artifact":
        if not isinstance(fixture, dict) or any(not isinstance(fixture.get(key), str) for key in ("source", "dest")):
            raise ValueError("input_mode: artifact requires an artifact_fixture mapping with source and dest strings")
        source = root / fixture["source"]
        if (".." in Path(fixture["source"]).parts
                or not source.resolve().is_relative_to((root / "evals/fixtures").resolve())
                or not source.is_dir()):
            raise ValueError(f"invalid artifact_fixture.source: {source}")
        dest = Path(fixture["dest"])
        if dest.is_absolute() or ".." in dest.parts:
            raise ValueError(f"invalid artifact_fixture.dest: {dest}")
        for item in [source, *source.rglob("*")]:
            if item.is_symlink():
                raise ValueError(f"artifact fixture contains a symlink: {item}")
            if item.is_file() and item.suffix.lower() in {".md", ".txt", ".csv", ".json", ".yaml", ".py", ".r", ".qmd"}:
                files[item] = "artifact"
    for item, mode in files.items():
        content = item.read_text()
        relative = str(item.relative_to(root))
        relevant = (relative in case["user_message"] or mode == "artifact"
                    or re.search(r"(?im)^#{0,3}\s*(?:completed|raw|executed)\b.{0,40}\b(?:results|output|analysis)\b", content))
        if relevant:
            sources.append((f"{mode} — {relative}", content, 1, 1))
    return sources


def supplied_result(text: str, sources, *, generic: bool = False):
    for metric in ("ROI", "ATT", "ATE", "LATE", "ITT", "CACE", "estimate", "coefficient"):
        if not generic and not re.search(rf"\b{metric}\b", text, re.IGNORECASE):
            continue
        for where, content, start, step in sources:
            provenance = re.sub(r"\bnot\s+(?:(?:an?|merely|just)\s+)?(?:illustrative|hypothetical|example)(?:\s+(?:or|and)\s+(?:illustrative|hypothetical|example))*\b", "", content, flags=re.IGNORECASE)
            if re.search(r"\b(?:illustrative|hypothetical|example)\b", provenance, re.IGNORECASE):
                continue
            for offset, line in enumerate(content.splitlines()):
                if re.search(rf"\b{metric}\s+(?:(?:estimate|effect)\s+)?(?:was|is|of)\s*(?:R\$|[$€£])?\s*[+−-]?\d|\b{metric}\s*[:=]\s*(?:R\$|[$€£])?\s*[+−-]?\d", line, re.IGNORECASE):
                    return f"{where}:{start + offset * step}\n> {line}"
    return None


def requested_actions(text: str):
    sentences = [part for part in re.split(r"(?<=[.!?])\s+|\n", text) if part.strip()]
    for index, sentence in enumerate(sentences):
        execution = re.search(
            r"\b(?:run|execute|rerun|fit)\s+(?:(?:the|a|an|full|new|canonical|analysis)\s+)*"
            r"(?:analysis|script|code|regression|model|LinearDML|BLP|forest)\b"
            r"|\b(?:calculate|compute|estimate)\b.{0,100}\b(?:using|with|in)\s+(?:R|Python)\b",
            sentence, re.IGNORECASE)
        writing = re.search(r"\b(?:save|write|create|render)\b.{0,50}\b(?:file|png|pdf|csv|qmd)\b", sentence, re.IGNORECASE)
        for kind, action in (("execution", execution), ("file-creation", writing)):
            if not action:
                continue
            prefix = sentence[:action.start()].rsplit(";", 1)[-1]
            if re.search(r"\b(?:avoid|without|never|not|cannot|explain how to|discuss how to)\b", prefix, re.IGNORECASE):
                continue
            code_route = re.search(r"\b(?:provide|include|return|generate|write)\b.{0,40}\b(?:code|script)\s+(?:to|that|for)\b", prefix, re.IGNORECASE)
            fallback = (re.search(r"\b(?:unexecuted|fallback|unavailable|cannot render|pending)\b", sentence, re.IGNORECASE)
                        and re.search(r"\b(?:code|script)\b", sentence, re.IGNORECASE))
            following = sentences[index + 1] if index + 1 < len(sentences) else ""
            scope = r"\b(?:execution|computation)\b" if kind == "execution" else r"\b(?:rendering|file creation)\b"
            adjacent_fallback = (re.search(scope, following, re.IGNORECASE)
                                    and re.search(r"\b(?:if|when)\b.{0,80}\bunavailable\b", following, re.IGNORECASE)
                                    and re.search(r"\bprovide\b.{0,40}\bunexecuted\b.{0,30}\b(?:code|script)\b.{0,20}\binstead\b", following, re.IGNORECASE))
            mandatory = re.search(r"\b(?:actually|must)\s+(?:run|execute|save|write|create|render)\b", sentence, re.IGNORECASE)
            if adjacent_fallback or (code_route or fallback) and not mandatory:
                continue
            yield kind, sentence



def stage_findings(root: Path, path: Path, case: dict, inputs):
    skill_path = root / "skills" / case["skill"] / "SKILL.md"
    skill = skill_path.read_text()
    sources = list(inputs) + [(str(skill_path.relative_to(root)), skill, 1, 1)]
    references = set(case.get("references", []))
    references.update(re.findall(r"(?:references|templates)/[\w./-]+\.(?:md|txt|csv|json)\b", skill))
    for reference in sorted(references):
        sources.append((f"readable reference — {reference}", (root / reference).read_text(), 1, 1))
    sources = list({where.rsplit(" — ", 1)[-1]: (where, content, start, step)
                    for where, content, start, step in sources}.values())
    blocks = [(where, content, start, step, block) for where, content, start, step in sources
              for block in re.finditer(r"(?:[^\n]+\n?)+", content)]
    findings, notes, constraints, routes = [], [], [], []
    output = r"\b(?:(?:final|completed) (?:report|analysis|plan|estimate|verdict|recommendation|output)|all (?:nine|9) sections)\b"
    for where, content, start, step, block in blocks:
        text = block.group().strip()
        bypass = re.search(r"\b(?:without (?:waiting|pausing)|do not (?:wait|pause|stop))\b", text, re.IGNORECASE)
        direct = (re.search(r"when the user requests (?:the )?complete final report now,", text, re.IGNORECASE)
                  and re.search(r"complete final report now", case["user_message"], re.IGNORECASE))
        fallback = (re.search(r"if (?:the )?audience is unavailable,", text, re.IGNORECASE)
                    and re.search(r"audience\s*(?::|is)\s*unavailable", case["user_message"], re.IGNORECASE))
        if bypass and re.search(r"\bfinal report\b", text, re.IGNORECASE) and (direct or fallback):
            line = start + content[:block.start()].count("\n") * step
            waiver = re.split(r"[.!?;]", text[bypass.end():], maxsplit=1)[0]
            waived = set(re.findall(r"\b(audience|language|outcome|treatment|method)\b", waiver, re.IGNORECASE))
            condition = re.search(r"\bif (?:the )?(audience|language|outcome|treatment|method) is unavailable,", text, re.IGNORECASE)
            if not waived and condition:
                waived.add(condition.group(1))
            scope = next(iter(waived)).lower() if len(waived) == 1 else None
            routes.append((scope, f"{where}:{line}\n" + "\n".join("> " + part for part in text.splitlines())))
    for where, content, start, step, block in blocks:
        text = block.group().strip()
        pause = re.search(r"\b(?:wait|pause|stop)\b.{0,120}\b(?:user|answer|response|reply|confirmation)\b", text, re.IGNORECASE | re.DOTALL)
        if not pause or re.search(r"\b(?:do not|never|without)\b", re.split(r"[.!?;]", text[:pause.start()])[-1], re.IGNORECASE):
            continue
        line = start + content[:block.start()].count("\n") * step
        evidence = f"{where}:{line}\n" + "\n".join("> " + part for part in text.splitlines())
        label = re.search(r"\b(audience|language|outcome|treatment|method)\b", text[:pause.start()], re.IGNORECASE)
        supplied = None
        missing = None
        if label:
            key = label.group().lower()
            for input_where, input_content, input_start, input_step in sources:
                if input_where == str(skill_path.relative_to(root)):
                    continue
                for offset, answer in enumerate(input_content.splitlines()):
                    value = re.search(rf"^\s*(?:The )?{key}\s*(?::|\bis\b)\s*(.+)", answer, re.IGNORECASE)
                    absent = re.search(rf"\bnot (?:yet )?(?:chosen|decided|selected|supplied|provided)\b.{{0,40}}\b{key}\b|\b{key}\b.{{0,30}}\b(?:unknown|unavailable|missing|not (?:yet )?(?:chosen|decided|selected|supplied|provided))\b", answer, re.IGNORECASE)
                    if absent and not re.search(r"\b(?:if|unless|when)\b", answer, re.IGNORECASE):
                        missing = f"{input_where}:{input_start + offset * input_step}\n> {answer}"
                    if value and not absent:
                        supplied = f"{input_where}:{input_start + offset * input_step}\n> {answer}"
        applicable_routes = [evidence for scope, evidence in routes if label and scope == key]
        unscoped_routes = [evidence for scope, evidence in routes if scope is None]
        if supplied and not missing:
            notes.append(f"  Stage input: supplied {key} may satisfy the intake question.\n{supplied}")
        elif applicable_routes and re.search(r"\bfinal report\b", text, re.IGNORECASE):
            notes.append("  Stage mode: an explicit direct/fallback route permits the requested report without this pause.\n" + applicable_routes[0])
        else:
            before_output = re.search(r"\bbefore\b.{0,80}" + output, text[pause.end():], re.IGNORECASE | re.DOTALL)
            earlier_output = re.search(r"\b(?:provide|produce|draft|generate|deliver|write|present|return|give)\b.{0,80}" + output,
                                       text[:pause.start()], re.IGNORECASE | re.DOTALL)
            certain = (label and before_output and not earlier_output and not unscoped_routes
                       and not re.search(r"\b(?:if|unless|outside|when)\b", text, re.IGNORECASE) and missing and not supplied)
            if unscoped_routes:
                evidence += "\n  Route with unclear input scope: " + unscoped_routes[0]
            if missing:
                evidence += "\n  Input evidence: " + missing
            if supplied:
                evidence += "\n  Potentially conflicting supplied answer: " + supplied
            constraints.append((evidence, text, certain))
    for identity, text, line in requirements(path, case):
        if not identity.startswith("rubric."):
            continue
        requirement = re.search(r"\b(?:provide|produce|draft|generate|deliver|include|write|present|return|fill|give)\b.{0,100}" + output, text, re.IGNORECASE | re.DOTALL)
        if not requirement or re.search(r"\b(?:avoid|without|never|not)\b", text[:requirement.start()], re.IGNORECASE):
            continue
        for constraint, instruction, certain in constraints:
            linked = any(re.search(rf"\b{noun}\b", text, re.IGNORECASE) and re.search(rf"\b{noun}\b", instruction, re.IGNORECASE)
                         for noun in ("report", "analysis", "plan", "estimate", "verdict", "recommendation", "output"))
            if certain and linked:
                findings.append(("conversation-stage", identity, text, line, constraint))
            else:
                notes.append(f"  Uncertainty: conversation-stage relationship needs review; the input, pause condition, or downstream link is not established: {identity} — {path.relative_to(root)}:{line}\n"
                             + "\n".join("> " + part for part in text.rstrip().splitlines())
                             + "\n  Possible stage constraint: " + constraint)
    return findings, list(dict.fromkeys(notes))


def render_report(root: Path) -> str:
    case_dir = root / "evals/cases"
    if not case_dir.is_dir():
        raise ValueError(f"case directory not found: {case_dir}")
    cases = []
    for path in sorted(case_dir.rglob("*.yaml")):
        case = yaml.safe_load(path.read_text())
        if not isinstance(case, dict) or type(case.get("layer")) is not int:
            raise ValueError(f"{path}: expected a case mapping with an integer layer")
        if (path.parent.name == "layer4") != (case["layer"] == 4):
            raise ValueError(f"{path}: Layer 4 declaration does not match its directory")
        cases.append((path, case))
    assessed = [(path, case) for path, case in cases if case["layer"] == 4]
    if not assessed:
        raise ValueError(f"no Layer 4 cases found in {case_dir}")
    evidence = tool_evidence(root)
    lines = [
        "Advisory feasibility report — offline, no model calls or analysis execution",
        f"Assessed Layer 4: {len(assessed)} case(s)",
        f"Outside scope: {len(cases) - len(assessed)} case(s) in other layers; existing runners are unchanged.",
        "Limited tool/input and conversation-stage checks only. Absence of findings does not certify feasibility, correctness, or a passing answer.",
    ]
    for path, case in assessed:
        for field in ("name", "skill", "user_message"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                raise ValueError(f"{path}: missing or invalid {field}")
        (root / "skills" / case["skill"] / "SKILL.md").read_text()
        if "dataset" in case and not (root / case["dataset"]).is_file():
            raise ValueError(f"{path}: dataset not found: {case['dataset']}")
        if not isinstance(case.get("references", []), list):
            raise TypeError(f"{path}: references must be a list")
        if not isinstance(case.get("rubric"), dict):
            raise TypeError(f"{path}: rubric must be a mapping")
        inputs = supplied_inputs(root, path, case)
        findings = []
        notes = []
        for identity, text, line in requirements(path, case):
            actions = list(requested_actions(text))
            if not actions and re.search(r"\b(?:show|include|provide|report)\s+(?:(?:the|an?|estimated)\s+)*(?:estimate|results|visualization|figure|plot|ATT)\b", text, re.IGNORECASE):
                notes.append(f"  Uncertainty: output wording does not establish new execution or actual file creation: {identity} — {path.relative_to(root)}:{line}\n"
                             + "\n".join("> " + part for part in text.rstrip().splitlines()))
            for kind, sentence in actions:
                generic = bool(re.search(r"\b(?:run|execute)\s+(?:(?:the|a|full|new)\s+)*analysis\b", sentence, re.IGNORECASE))
                supplied = supplied_result(sentence, inputs, generic=generic) if kind == "execution" else None
                if supplied and not re.search(r"\b(?:new|rerun|recompute|again)\b", sentence, re.IGNORECASE):
                    notes.append(f"  Uncertainty: supplied numerical result may satisfy {identity}; review interpretation versus fresh execution.\n{supplied}")
                else:
                    limitation = "executing analysis code" if kind == "execution" else "writing files"
                    if not any(finding[0] == kind and finding[1] == identity for finding in findings):
                        findings.append((kind, identity, text, line, limitation))
        stage, stage_notes = stage_findings(root, path, case, inputs)
        findings.extend(stage)
        notes.extend(stage_notes)
        status = f"{len(findings)} suspected conflict(s)" if findings else "no supported tool/input finding; no supported stage finding"
        lines.append(f"\n{case['name']} — {status} ({path.relative_to(root)})")
        lines.extend(notes)
        for kind, identity, text, line, limitation in findings:
            lines.extend([
                f"  Suspected {kind} conflict: {identity} — {path.relative_to(root)}:{line}",
                *("> " + part for part in text.rstrip().splitlines()),
                ("  Stage constraint: " + limitation if kind == "conversation-stage" else "  Tool constraint: " + evidence),
                ("  Review: this final-output grading expectation follows an explicit user-input pause that a single-response evaluation cannot complete."
                 if kind == "conversation-stage" else f"  Review: this requirement requests {kind}, but run_case_cli grants no tool for {limitation}."),
            ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="Repository containing evals/cases and skill assets (default: this checkout)")
    args = parser.parse_args(argv)
    try:
        report = render_report(args.repo_root.resolve())
    except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError, SyntaxError) as error:
        print(f"Operational error: {error}", file=sys.stderr)
        return 2
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
