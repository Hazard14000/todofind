"""Lógica de varredura de arquivos em busca de marcadores TODO/FIXME/etc."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

DEFAULT_TAGS = ("TODO", "FIXME", "HACK", "XXX", "BUG", "NOTE")

DEFAULT_IGNORE_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
        ".tox",
        ".mypy_cache",
        ".pytest_cache",
        "dist",
        "build",
        ".idea",
        ".vscode",
    }
)

# Arquivos maiores que isso são ignorados (provavelmente binários ou gerados).
MAX_FILE_SIZE = 1_000_000


@dataclass(frozen=True)
class Finding:
    """Um marcador encontrado em um arquivo."""

    path: str
    line: int
    tag: str
    text: str
    author: str = ""


def _build_pattern(tags: Iterable[str], ignore_case: bool = False) -> re.Pattern[str]:
    escaped = "|".join(re.escape(t) for t in tags)
    # Ex.: "# TODO: ajustar", "// FIXME(joao) quebrar", "/* HACK - gambiarra */"
    flags = re.IGNORECASE if ignore_case else 0
    return re.compile(rf"\b({escaped})\b\s*(?:\(([^)]*)\))?\s*[:\-]?\s*(.*)", flags)


def _canonical_tag(matched: str, tags: tuple[str, ...]) -> str:
    # re.IGNORECASE também casa grafias Unicode (ex.: "İ", "K" kelvin); devolve a
    # tag configurada correspondente, em maiúsculas, para que a contagem funcione.
    for tag in tags:
        if re.fullmatch(re.escape(tag), matched, re.IGNORECASE):
            return tag.upper()
    return matched.upper()


def scan_file(
    path: str | os.PathLike[str],
    tags: Iterable[str] = DEFAULT_TAGS,
    ignore_case: bool = False,
) -> list[Finding]:
    """Varre um único arquivo e devolve os marcadores encontrados."""
    p = Path(path)
    tags = tuple(tags)
    pattern = _build_pattern(tags, ignore_case)
    findings: list[Finding] = []
    try:
        if p.stat().st_size > MAX_FILE_SIZE:
            return findings
        with p.open("r", encoding="utf-8", errors="strict") as fh:
            for lineno, line in enumerate(fh, start=1):
                match = pattern.search(line)
                if match:
                    text = match.group(3).strip().rstrip("*/").strip()
                    author = (match.group(2) or "").strip()
                    tag = _canonical_tag(match.group(1), tags) if ignore_case else match.group(1)
                    findings.append(Finding(str(p), lineno, tag, text, author))
    except (UnicodeDecodeError, OSError):
        # Arquivo binário ou ilegível: ignora silenciosamente.
        return []
    return findings


def _iter_files(root: Path, ignore_dirs: frozenset[str]) -> Iterator[Path]:
    if root.is_file():
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in ignore_dirs)
        for name in sorted(filenames):
            yield Path(dirpath) / name


def scan_path(
    root: str | os.PathLike[str],
    tags: Iterable[str] = DEFAULT_TAGS,
    ignore_dirs: Iterable[str] = DEFAULT_IGNORE_DIRS,
    ignore_case: bool = False,
) -> list[Finding]:
    """Varre um arquivo ou diretório recursivamente."""
    tags = tuple(tags)
    ignore = frozenset(ignore_dirs)
    results: list[Finding] = []
    for file in _iter_files(Path(root), ignore):
        results.extend(scan_file(file, tags, ignore_case))
    return results
