import json

from todofind.cli import main
from todofind.config import _parse_tool_todofind_fallback, load_config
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


def test_cli_csv_summary(tmp_path, capsys):
    root = make_project(tmp_path)
    (root / "c.py").write_text("# TODO: revisar\n")
    args = [str(root), "--summary", "--format", "csv", "-t", "FIXME,BUG,TODO"]
    assert main([*args, "--fail-on-found"]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "tag,count", "FIXME,1", "BUG,0", "TODO,2", "total,3",
    ]


def test_cli_csv_summary_empty(tmp_path, capsys):
    assert main([str(tmp_path), "--format", "csv", "--summary", "-t", "TODO"]) == 0
    assert capsys.readouterr().out.splitlines() == ["tag,count", "TODO,0", "total,0"]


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


def test_pyproject_config_tags_and_ignore_dirs(tmp_path, capsys):
    root = make_project(tmp_path)
    (root / "vendor").mkdir()
    (root / "vendor" / "third_party.py").write_text("# TODO: ignorar pasta vendor\n")
    (root / "pyproject.toml").write_text(
        '[tool.todofind]\n'
        'tags = ["todo", "fixme"]\n'
        'ignore_dirs = ["vendor"]\n',
        encoding="utf-8",
    )

    assert main([str(root), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [(item["tag"], item["text"]) for item in data] == [
        ("TODO", "trocar por constante"),
        ("FIXME", "quebra com None"),
    ]
    assert not any("vendor" in item["path"] for item in data)
    assert not any("node_modules" in item["path"] for item in data)


def test_pyproject_config_discovered_in_parent_and_overridden_by_cli(tmp_path, capsys):
    sub = tmp_path / "pkg"
    sub.mkdir()
    (sub / "mod.py").write_text("# HACK: temporário\n# TODO: pendente\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.todofind]\ntags = ["TODO"]\n',
        encoding="utf-8",
    )

    assert main([str(sub), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [item["tag"] for item in data] == ["TODO"]

    # Opção --tags na linha de comando sobrescreve pyproject.toml.
    assert main([str(sub), "-t", "HACK", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [item["tag"] for item in data] == ["HACK"]


def test_pyproject_config_ignore_alias_and_fallback_parser(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[tool.todofind]\n'
        'ignore = ["generated", "tmp_out"]\n',
        encoding="utf-8",
    )
    cfg = load_config(tmp_path)
    assert cfg.tags is None
    assert cfg.ignore_dirs == ("generated", "tmp_out")

    sample = (
        "[project]\n"
        'name = "demo"\n\n'
        "[tool.todofind]\n"
        'tags = [\n'
        '  "TODO", # marcador padrão\n'
        '  "FIXME",\n'
        "]\n"
        'ignore_dirs = ["vendor", "generated"]\n'
    )
    parsed = _parse_tool_todofind_fallback(sample)
    assert parsed == {"tags": ["TODO", "FIXME"], "ignore_dirs": ["vendor", "generated"]}
