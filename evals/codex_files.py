"""Read-only file callbacks for Codex app-server dynamic tools."""
import json
import os
import re
import stat
import sys
from contextlib import contextmanager
from fnmatch import fnmatchcase
from pathlib import Path

_MAX_CHARS = 32_000
TOOL_DEFINITIONS = [
    {"type": "function", "name": "Read",
     "description": "Read numbered UTF-8 text lines. Defaults: offset 1, limit 200; "
                    "limit at most 2000. Output is bounded to 32,000 characters with a "
                    "next offset. A single longer line is unsupported.",
     "inputSchema": {"type": "object", "properties": {
         "file_path": {"type": "string"}, "offset": {"type": "integer", "minimum": 1},
         "limit": {"type": "integer", "minimum": 1, "maximum": 2000}},
         "required": ["file_path"], "additionalProperties": False}},
    {"type": "function", "name": "Glob",
     "description": "Find approved staged files by relative glob; ** crosses directories. "
                    "Optional path selects a directory (default workspace). "
                    "At most 200 results and 32,000 characters; truncation is disclosed.",
     "inputSchema": {"type": "object", "properties": {
         "pattern": {"type": "string"}, "path": {"type": "string"}},
         "required": ["pattern"], "additionalProperties": False}},
    {"type": "function", "name": "Grep",
     "description": "Search approved UTF-8 text with a Python regular expression and return "
                    "path:line:text. Optional path selects a file or directory (default "
                    "workspace); glob filters filenames or relative paths. Binary files "
                    "and overlong lines are skipped with notice. At most 200 results and "
                    "32,000 characters; truncation is disclosed.",
     "inputSchema": {"type": "object", "properties": {
         "pattern": {"type": "string"}, "path": {"type": "string"},
         "glob": {"type": "string"}},
         "required": ["pattern"], "additionalProperties": False}},
]


def _resolve(value: str, workspace: Path, roots: tuple[Path, ...]) -> Path:
    path = Path(value)
    if ".." in path.parts:
        raise ValueError("Path traversal is not allowed.")
    resolved = (workspace / path).resolve(strict=True)
    if not any(resolved.is_relative_to(root) for root in roots):
        raise ValueError("Path is outside approved readable roots.")
    return resolved


@contextmanager
def _opened(path: Path):
    # Reopen canonical components without following symlinks swapped after resolve.
    descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for component in path.parts[1:]:
            child = os.open(component, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                            dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        yield descriptor
    finally:
        os.close(descriptor)


def _lines(path: Path):
    with _opened(path) as descriptor:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("Requested path must be a regular text file.")
        with os.fdopen(os.dup(descriptor), encoding="utf-8") as source:
            number = 0
            while line := source.readline(_MAX_CHARS + 1):
                number += 1
                if "\0" in line:
                    raise ValueError("Binary files are not supported.")
                if len(line) > _MAX_CHARS:
                    raise ValueError("A source line exceeds the 32,000-character read bound.")
                yield number, line.rstrip("\r\n")


def _read(path: Path, label: str, offset: int, limit: int) -> str:
    output = []
    size = 0
    for number, line in _lines(path):
        if number < offset:
            continue
        evidence = f"{label}:{number}:{line}"
        if len(output) == limit or size + len(evidence) + 1 > _MAX_CHARS - 100:
            if not output:
                raise ValueError("A source line exceeds the 32,000-character output bound.")
            output.append(f"[Read truncated; next offset: {number}.]")
            break
        output.append(evidence)
        size += len(evidence) + 1
    return "\n".join(output) or "[No lines at requested offset.]"


def _matches(parts: tuple[str, ...], pattern: tuple[str, ...]) -> bool:
    if not pattern:
        return not parts
    if pattern[0] == "**":
        return _matches(parts, pattern[1:]) or bool(parts) and _matches(parts[1:], pattern)
    return bool(parts) and fnmatchcase(parts[0], pattern[0]) and _matches(parts[1:], pattern[1:])


def _files(path: Path, workspace: Path, roots: tuple[Path, ...], ancestors=frozenset(),
           glob_parts: tuple[str, ...] | None = None):
    resolved = _resolve(str(path), workspace, roots)
    with _opened(resolved) as descriptor:
        info = os.fstat(descriptor)
        if stat.S_ISREG(info.st_mode):
            yield path, resolved
            return
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("Search paths must be regular files or directories.")
        identity = info.st_dev, info.st_ino
        if identity in ancestors:
            raise ValueError("Cyclic paths are not allowed.")
        if glob_parts == ():
            return
        if glob_parts and glob_parts[0] == "**":
            glob_parts = None
        entries = sorted(os.listdir(descriptor))
    for entry in entries:
        if glob_parts is not None and not fnmatchcase(entry, glob_parts[0]):
            continue
        remaining = glob_parts[1:] if glob_parts is not None else None
        yield from _files(path / entry, workspace, roots, ancestors | {identity}, remaining)


def _label(path: Path, workspace: Path) -> str:
    return str(path.relative_to(workspace)) if path.is_relative_to(workspace) else str(path)


def _search(name: str, path: Path, workspace: Path, roots: tuple[Path, ...],
            pattern: str, file_glob: str) -> str:
    expression = re.compile(pattern) if name == "Grep" else None
    output, size, skipped = [], 0, 0
    glob_parts = Path(pattern).parts if name == "Glob" else None
    for staged, resolved in _files(path, workspace, roots, glob_parts=glob_parts):
        relative = staged.relative_to(path) if staged != path else Path(staged.name)
        if name == "Glob":
            if not _matches(relative.parts, Path(pattern).parts):
                continue
            found = [_label(staged, workspace)]
        else:
            target = relative.parts if "/" in file_glob else (staged.name,)
            if not _matches(target, Path(file_glob).parts):
                continue
            found = (f"{_label(staged, workspace)}:{number}:{line}"
                     for number, line in _lines(resolved) if expression.search(line))
        try:
            for evidence in found:
                if len(output) == 200 or size + len(evidence) + 1 > _MAX_CHARS - 150:
                    output.append(f"[{name} truncated at 200 results or 32,000 characters.]")
                    return "\n".join(output)
                output.append(evidence)
                size += len(evidence) + 1
        except (ValueError, UnicodeError):
            skipped += 1
    if skipped:
        output.append(f"[Skipped {skipped} binary, non-UTF-8, or overlong-line file(s).]")
    return "\n".join(output) or "[No matches.]"


def call_tool(name: str, arguments: dict, workspace: Path,
              readable_roots: tuple[Path, ...] = ()) -> dict:
    """Return an app-server result; tool failures never expose host exception text."""
    try:
        if name not in ("Read", "Glob", "Grep"):
            raise ValueError("Unknown tool; expected Read, Glob, or Grep.")
        allowed = {"file_path", "offset", "limit"} if name == "Read" else {"pattern", "path"}
        if name == "Grep":
            allowed.add("glob")
        if not isinstance(arguments, dict) or set(arguments) - allowed:
            raise ValueError("Invalid tool arguments.")
        required = "file_path" if name == "Read" else "pattern"
        for key in {required, *(key for key in arguments if key not in ("offset", "limit"))}:
            if not isinstance(arguments.get(key), str) or not arguments[key]:
                raise ValueError(f"{key} must be a nonempty string.")
        workspace = workspace.resolve(strict=True)
        roots = (workspace, *(root.resolve(strict=True) for root in readable_roots))
        value = arguments.get("file_path", arguments.get("path", "."))
        resolved = _resolve(value, workspace, roots)
        staged = workspace / value
        if name == "Read":
            offset, limit = arguments.get("offset", 1), arguments.get("limit", 200)
            if type(offset) is not int or offset < 1 or type(limit) is not int or not 1 <= limit <= 2000:
                raise ValueError("offset must be positive; limit must be an integer from 1 to 2000.")
            result = _read(resolved, _label(staged, workspace), offset, limit)
        else:
            for key in ("pattern", "glob") if name == "Glob" else ("glob",):
                glob = Path(arguments.get(key, "*"))
                if glob.is_absolute() or ".." in glob.parts:
                    raise ValueError("Globs must be relative and cannot contain traversal.")
            if name == "Glob" and not resolved.is_dir():
                raise ValueError("Glob path must be a directory.")
            result = _search(name, staged, workspace, roots, arguments["pattern"], arguments.get("glob", "*"))
        success = True
    except re.error:
        result, success = "Invalid regular expression.", False
    except (ValueError, UnicodeError) as error:
        result, success = str(error), False
    except RuntimeError:
        result, success = "Cyclic paths are not allowed.", False
    except OSError:
        result, success = "Requested path is missing, inaccessible, or changed during access.", False
    return {"contentItems": [{"type": "inputText", "text": result}], "success": success}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    result = call_tool(request["name"], request["arguments"], Path(request["workspace"]),
                       tuple(Path(root) for root in request["readable_roots"]))
    json.dump(result, sys.stdout)
