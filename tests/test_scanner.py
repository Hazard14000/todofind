import json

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
    assert found[0].author == ""
    assert found[1].author == "ana"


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
    assert {"path", "line", "tag", "text", "author"} <= set(data[0])
    assert data[1]["author"] == "ana"


def test_cli_csv_output(tmp_path, capsys):
    root = make_project(tmp_path)
    assert main([str(root), "--format", "csv"]) == 0
    rows = capsys.readouterr().out.splitlines()
    assert rows[0] == "path,line,tag,text"
    assert any(",1,TODO,trocar por constante" in row for row in rows[1:])


def test_cli_summary(tmp_path, capsys):
    root = make_project(tmp_path)
    main([str(root), "--summary"])
    out = capsys.readouterr().out
    assert "TODO: 1" in out
    assert "total: 4" in out


def test_cli_json_summary(tmp_path, capsys):
    root = make_project(tmp_path)
    assert main([str(root), "--summary", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out) == {"TODO": 1, "FIXME": 1, "HACK": 1, "XXX": 0, "BUG": 0, "NOTE": 1, "total": 4}


def test_cli_fail_on_found(tmp_path):
    root = make_project(tmp_path)
    assert main([str(root), "--fail-on-found"]) == 1
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main([str(empty), "--fail-on-found"]) == 0


def make_lowercase_project(tmp_path):
    (tmp_path / "d.py").write_text("# todo: minúsculo\nx = 1  # Fixme(ana) misto\n")
    return tmp_path


def test_ignore_case_finds_lowercase_and_mixed_tags(tmp_path):
    root = make_lowercase_project(tmp_path)
    found = scan_file(root / "d.py", ignore_case=True)
    assert [(f.line, f.tag) for f in found] == [(1, "TODO"), (2, "FIXME")]
    assert found[0].text == "minúsculo"
    assert found[1].text == "misto"


def test_case_sensitive_by_default(tmp_path):
    root = make_lowercase_project(tmp_path)
    assert scan_file(root / "d.py") == []
    assert scan_path(root) == []


def test_cli_ignore_case(tmp_path, capsys):
    root = make_lowercase_project(tmp_path)
    assert main([str(root), "--ignore-case"]) == 0
    out = capsys.readouterr().out
    assert "[TODO] minúsculo" in out
    assert "[FIXME] misto" in out
    assert main([str(root), "-i", "--summary"]) == 0
    assert "total: 2" in capsys.readouterr().out


def test_cli_case_sensitive_by_default(tmp_path, capsys):
    root = make_lowercase_project(tmp_path)
    assert main([str(root)]) == 0
    assert capsys.readouterr().out == ""


def test_cli_ignore_case_unicode_spelling_counts_under_configured_tag(tmp_path, capsys):
    (tmp_path / "e.py").write_text("# F\u0130XME: grafia unicode\n# hac\u212a: kelvin\n")
    assert main([str(tmp_path), "-i", "--summary"]) == 0
    out = capsys.readouterr().out
    assert "FIXME: 1" in out
    assert "HACK: 1" in out
    assert "total: 2" in out


def test_cli_missing_path_returns_clear_error(tmp_path, capsys):
    missing = tmp_path / "nao-existe"
    assert main([str(missing)]) == 2
    assert f"erro: caminho não encontrado: {missing}" in capsys.readouterr().err