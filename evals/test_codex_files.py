"""Offline checks through the model-facing file-tool callback."""
import os
import sys

import codex_files
import pytest


def test_read_returns_source_lines_and_continuation(tmp_path):
    (tmp_path / "data.csv").write_text("treatment,outcome\n0,2\n1,4\n")

    first = codex_files.call_tool("Read", {"file_path": "data.csv", "limit": 2}, tmp_path)
    assert first == {
        "contentItems": [{"type": "inputText", "text":
                          "data.csv:1:treatment,outcome\ndata.csv:2:0,2\n"
                          "[Read truncated; next offset: 3.]"}],
        "success": True,
    }
    last = codex_files.call_tool("Read", {"file_path": "data.csv", "offset": 3}, tmp_path)
    assert last == {"contentItems": [{"type": "inputText", "text": "data.csv:3:1,4"}],
                    "success": True}


def test_three_schemas_and_search_follow_only_approved_plugin_links(tmp_path):
    workspace, plugin = tmp_path / "workspace", tmp_path / "plugin"
    workspace.mkdir()
    plugin.mkdir()
    (plugin / "model.py").write_text("# IV template\ncoefficient = 0.5\n")
    (plugin / "notes.md").write_text("IV guidance\n")
    (workspace / "templates").symlink_to(plugin, target_is_directory=True)
    (workspace / "data.csv").write_text("IV,outcome\n")
    assert [tool["name"] for tool in codex_files.TOOL_DEFINITIONS] == ["Read", "Glob", "Grep"]
    for tool in codex_files.TOOL_DEFINITIONS:
        assert tool["type"] == "function"
        assert tool["inputSchema"]["additionalProperties"] is False

    found = codex_files.call_tool("Glob", {"pattern": "**/*.py"}, workspace, (plugin,))
    assert found == {"contentItems": [{"type": "inputText", "text": "templates/model.py"}],
                     "success": True}
    search = codex_files.call_tool("Grep", {"pattern": "IV", "glob": "*.py"}, workspace, (plugin,))
    assert search == {"contentItems": [{"type": "inputText", "text": "templates/model.py:1:# IV template"}],
                      "success": True}
    read = codex_files.call_tool("Read", {"file_path": "templates/model.py"}, workspace, (plugin,))
    assert read["success"] is True
    assert "templates/model.py:2:coefficient = 0.5" in read["contentItems"][0]["text"]
    filtered = codex_files.call_tool("Glob", {"pattern": "*.md", "path": str(plugin)}, workspace, (plugin,))
    assert filtered["success"] is True
    assert str(plugin / "notes.md") in filtered["contentItems"][0]["text"]


@pytest.mark.parametrize("pattern", ["templates/python/*.md", "templates/**/*.md"])
def test_targeted_glob_avoids_unrelated_escape_links_and_cycles(tmp_path, pattern):
    workspace, plugin = tmp_path / "workspace", tmp_path / "plugin"
    workspace.mkdir()
    (plugin / "python").mkdir(parents=True)
    (plugin / "python" / "iv.md").write_text("IV template\n")
    (workspace / "templates").symlink_to(plugin, target_is_directory=True)
    private = tmp_path / "private"
    private.mkdir()
    (private / "secret.md").write_text("private-content\n")
    (workspace / "unrelated").symlink_to(private, target_is_directory=True)
    (workspace / "cycle").symlink_to(workspace, target_is_directory=True)

    result = codex_files.call_tool("Glob", {"pattern": pattern}, workspace, (plugin,))
    assert result == {"contentItems": [{"type": "inputText", "text": "templates/python/iv.md"}],
                      "success": True}
    for matching in ("unrelated/*.md", "cycle/**/*.md"):
        denied = codex_files.call_tool("Glob", {"pattern": matching}, workspace, (plugin,))
        assert denied["success"] is False
        assert "private" not in str(denied)


@pytest.mark.parametrize("name, arguments", [
    ("Bash", {"command": "echo unsafe"}),
    ("Read", {"file_path": "file.txt", "offset": True}),
    ("Read", {"file_path": "file.txt", "limit": 0}),
    ("Read", {"file_path": "file.txt", "extra": "ignored?"}),
    ("Read", {"file_path": 1}),
    ("Grep", {"pattern": "["}),
    ("Grep", {"pattern": "x", "glob": 1}),
    ("Glob", {"pattern": "../*"}),
    ("Glob", {"pattern": "*", "path": 1}),
])
def test_invalid_model_arguments_are_unsuccessful(tmp_path, name, arguments):
    (tmp_path / "file.txt").write_text("x\n")
    result = codex_files.call_tool(name, arguments, tmp_path)
    assert result["success"] is False
    assert result["contentItems"][0]["type"] == "inputText"
    assert result["contentItems"][0]["text"]


def test_all_tools_reject_symlink_escape_without_leaking_target(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    secret = tmp_path / "private-name.txt"
    secret.write_text("private-content\n")
    (workspace / "escape.txt").symlink_to(secret)
    for name, arguments in [("Read", {"file_path": "escape.txt"}),
                            ("Glob", {"pattern": "**/*"}),
                            ("Grep", {"pattern": "private"})]:
        result = codex_files.call_tool(name, arguments, workspace)
        assert result["success"] is False
        assert "private-name" not in str(result)
        assert "private-content" not in str(result)
    for path in [str(secret), "../private-name.txt"]:
        assert codex_files.call_tool("Read", {"file_path": path}, workspace)["success"] is False


def test_search_rejects_directory_cycles_and_read_rejects_binary(tmp_path):
    (tmp_path / "cycle").symlink_to(tmp_path, target_is_directory=True)
    result = codex_files.call_tool("Glob", {"pattern": "**/*"}, tmp_path)
    assert result["success"] is False
    assert "cycl" in result["contentItems"][0]["text"].lower()
    (tmp_path / "binary.bin").write_bytes(b"data\0private\n")
    assert codex_files.call_tool("Read", {"file_path": "binary.bin"}, tmp_path)["success"] is False


def test_search_output_bounds_are_disclosed(tmp_path):
    (tmp_path / "many.txt").write_text("match\n" * 201)
    result = codex_files.call_tool("Grep", {"pattern": "match"}, tmp_path)
    assert result["success"] is True
    text = result["contentItems"][0]["text"]
    assert "many.txt:200:match" in text
    assert "many.txt:201:match" not in text
    assert "truncated" in text.lower()


def test_grep_searches_an_explicit_file_and_discloses_nontext_skips(tmp_path):
    (tmp_path / "data.csv").write_text("exposure,outcome\n1,4\n")
    (tmp_path / "binary.bin").write_bytes(b"\xff\0")
    exact = codex_files.call_tool("Grep", {"pattern": "outcome", "path": "data.csv"}, tmp_path)
    assert exact == {"contentItems": [{"type": "inputText", "text": "data.csv:1:exposure,outcome"}],
                     "success": True}
    all_files = codex_files.call_tool("Grep", {"pattern": "outcome"}, tmp_path)
    assert all_files["success"] is True
    assert "data.csv:1:exposure,outcome" in all_files["contentItems"][0]["text"]
    assert "Skipped 1" in all_files["contentItems"][0]["text"]


def test_callbacks_do_not_mutate_or_execute_source(tmp_path):
    script = "from pathlib import Path\nPath('executed.txt').write_text('bad')\n"
    (tmp_path / "generated.py").write_text(script)
    (tmp_path / "generated.R").write_text("writeLines('bad', 'executed.txt')\n")
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    active = True

    def check_boundary(event, arguments):
        if not active:
            return
        if event == "open":
            assert not arguments[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
        assert event not in {"os.system", "subprocess.Popen", "os.exec", "os.posix_spawn",
                             "os.remove", "os.rename", "os.mkdir", "os.rmdir"}
        assert not event.startswith("socket.")

    sys.addaudithook(check_boundary)
    try:
        for name, arguments in [("Read", {"file_path": "generated.py"}),
                                ("Read", {"file_path": "generated.R"}),
                                ("Glob", {"pattern": "**/*"}),
                                ("Grep", {"pattern": "bad"})]:
            assert codex_files.call_tool(name, arguments, tmp_path)["success"] is True
    finally:
        active = False
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == before


def test_symlink_replaced_after_resolution_is_rejected(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    safe = workspace / "safe.txt"
    safe.write_text("staged\n")
    secret = tmp_path / "private.txt"
    secret.write_text("private-content\n")
    original_open = os.open

    def replace_at_open(path, flags, *args, **kwargs):
        if path == "safe.txt":
            safe.unlink()
            safe.symlink_to(secret)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", replace_at_open)
    result = codex_files.call_tool("Read", {"file_path": "safe.txt"}, workspace)
    assert result["success"] is False
    assert "private" not in str(result)


def test_character_bound_preserves_a_read_continuation(tmp_path):
    (tmp_path / "long.txt").write_text(("x" * 1000 + "\n") * 40)
    first = codex_files.call_tool("Read", {"file_path": "long.txt"}, tmp_path)
    assert first["success"] is True
    text = first["contentItems"][0]["text"]
    assert len(text) <= 32_000
    assert "[Read truncated; next offset: 32.]" in text
    last = codex_files.call_tool("Read", {"file_path": "long.txt", "offset": 32}, tmp_path)
    assert "long.txt:40:" in last["contentItems"][0]["text"]
    assert "truncated" not in last["contentItems"][0]["text"]
