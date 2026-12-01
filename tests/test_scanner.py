import json
from io import StringIO

from todofind.cli import main
from todofind.scanner import scan_file, scan_path


def make_project(tmp_path):
    (tmp_path / "a.py").write_text(
        "x = 1  # TODO: trocar por constante\n"
        "y = 2\n"
        "# FIXME(ana) quebra com None\n"
    )
    (tmp_path / "b.js").write_text("// HACK - gambiarra temporária\n/* NOTE: ok */\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "lib.js").write_text("// TODO: não deve aparecer\n")
    (tmp_path / "blob.bin").write_bytes(b"\xff\xfe\x00TODO\x00\x80")
    return tmp_path


def test_scan_file_finds_tags_and_lines(tmp_path):
    root = make_project(tmp_path)
    found = scan_file(root / "a.py")
    assert [(f.line, f.tag) for f in found] == [(1, "TODO"), (3, "FIXME")]
    assert found[0].text == "trocar por constante"
    assert found[1].text == "quebra com None"


def test_scan_path_ignores_dirs_and_binaries(tmp_path):
    root = make_project(tmp_path)
    found = scan_path(root)
    paths = {f.path for f in found}
    assert not any("node_modules" in p for p in paths)
    assert not any(p.endswith("blob.bin") for p in paths)
    assert len(found) == 4


def test_custom_tags(tmp_path):
    root = make_project(tmp_path)
    found = scan_path(root, tags=["HACK"])
    assert [f.tag for f in found] == ["HACK"]


def test_word_boundary_avoids_false_positives(tmp_path):
    f = tmp_path / "c.txt"
    f.write_text("mastodon TODOLIST autodo\n")
    assert scan_file(f) == []


def test_cli_json_output(tmp_path, capsys):
    root = make_project(tmp_path)
    assert main([str(root), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) == 4
    assert {"path", "line", "tag", "text"} <= set(data[0])


def test_cli_summary(tmp_path, capsys):
    root = make_project(tmp_path)
    main([str(root), "--summary"])
    out = capsys.readouterr().out
    assert "TODO: 1" in out
    assert "total: 4" in out


def test_cli_uses_colors_only_for_terminals(tmp_path, monkeypatch):
    class Terminal(StringIO):
        def isatty(self):
            return True

    output = Terminal()
    monkeypatch.setattr("todofind.cli.sys.stdout", output)
    assert main([str(make_project(tmp_path))]) == 0
    assert "\033[" in output.getvalue()


def test_cli_fail_on_found(tmp_path):
    root = make_project(tmp_path)
    assert main([str(root), "--fail-on-found"]) == 1
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main([str(empty), "--fail-on-found"]) == 0
