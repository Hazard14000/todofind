"""Leitura de configuração do todofind a partir de pyproject.toml."""

from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # Python < 3.11
    try:
        import tomli as tomllib  # type: ignore[import-not-found,no-redef]
    except ModuleNotFoundError:
        tomllib = None  # type: ignore[assignment]


@dataclass(frozen=True)
class Config:
    """Opções carregadas da seção [tool.todofind] do pyproject.toml."""

    tags: tuple[str, ...] | None = None
    ignore_dirs: tuple[str, ...] | None = None


def find_pyproject(start: str | os.PathLike[str]) -> Path | None:
    """Procura pyproject.toml a partir de `start` subindo na árvore de diretórios."""
    path = Path(start).resolve()
    directory = path if path.is_dir() else path.parent
    for candidate_dir in (directory, *directory.parents):
        candidate = candidate_dir / "pyproject.toml"
        if candidate.is_file():
            return candidate
    return None


def _strip_toml_comment(line: str) -> str:
    """Remove comentários `# ...` fora de strings simples ou duplas."""
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_double and ch == "\\":
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def _parse_tool_todofind_fallback(text: str) -> dict[str, Any]:
    """Parser mínimo (sem dependências) da seção `[tool.todofind]` para Python 3.9/3.10."""
    in_section = False
    result: dict[str, Any] = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        cleaned = _strip_toml_comment(lines[i]).strip()
        i += 1
        if not cleaned:
            continue
        if cleaned.startswith("[") and cleaned.endswith("]"):
            header = cleaned[1:-1].strip()
            in_section = header == "tool.todofind"
            continue
        if not in_section or "=" not in cleaned:
            continue
        key, raw_val = cleaned.split("=", 1)
        key = key.strip()
        val_buf = raw_val.strip()
        # Junta arrays multilinha até fechar o colchete.
        if val_buf.startswith("["):
            while val_buf.count("[") > val_buf.count("]") and i < len(lines):
                val_buf += " " + _strip_toml_comment(lines[i]).strip()
                i += 1
        try:
            parsed = ast.literal_eval(re.sub(r",\s*\]", "]", val_buf))
        except (SyntaxError, ValueError):
            continue
        result[key] = parsed
    return result


def _read_tool_section(pyproject_path: Path) -> dict[str, Any]:
    try:
        text = pyproject_path.read_text(encoding="utf-8")
    except OSError:
        return {}
    if tomllib is not None:
        try:
            data = tomllib.loads(text)
        except ValueError:
            return {}
        tool = data.get("tool")
        if not isinstance(tool, dict):
            return {}
        section = tool.get("todofind")
        return section if isinstance(section, dict) else {}
    return _parse_tool_todofind_fallback(text)


def _normalize_string_list(value: Any, *, upper: bool = False) -> tuple[str, ...] | None:
    if not isinstance(value, list):
        return None
    items: list[str] = []
    for entry in value:
        if isinstance(entry, str):
            item = entry.strip()
            if item:
                items.append(item.upper() if upper else item)
    return tuple(items)


def load_config(start: str | os.PathLike[str] = ".") -> Config:
    """Carrega `[tool.todofind]` do pyproject.toml mais próximo de `start`."""
    pyproject = find_pyproject(start)
    if pyproject is None:
        return Config()
    section = _read_tool_section(pyproject)
    if not section:
        return Config()
    tags = _normalize_string_list(section.get("tags"), upper=True)
    raw_ignore = section.get("ignore_dirs")
    if raw_ignore is None:
        raw_ignore = section.get("ignore")
    ignore_dirs = _normalize_string_list(raw_ignore, upper=False)
    return Config(tags=tags, ignore_dirs=ignore_dirs)
