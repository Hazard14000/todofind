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


def _build_pattern(tags: Iterable[str]) -> re.Pattern[str]:
    escaped = "|".join(re.escape(t) for t in tags)
    # Ex.: "# TODO: ajustar", "// FIXME(joao) quebrar", "/* HACK - gambiarra */"
    return re.compile(rf"\b({escaped})\b\s*(?:\(([^)]*)\))?\s*[:\-]?\s*(.*)")


def scan_file(path: str | os.PathLike[str], tags: Iterable[str] = DEFAULT_TAGS) -> list[Finding]:
    """Varre um único arquivo e devolve os marcadores encontrados."""
    p = Path(path)
    pattern = _build_pattern(tags)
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
                    findings.append(Finding(str(p), lineno, match.group(1), text, author))
    except (UnicodeDecodeError, OSError):
        # Arquivo binário ou ilegível: ignora silenciosamente.
        return []
    return findings


def _gitignore_patterns(root: Path) -> tuple[str, ...]:
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        return ()
    try:
        return tuple(
            line.strip().lstrip("/")
            for line in gitignore.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith(("#", "!"))
        )
    except OSError:
        return ()


def _is_ignored(relative: str, patterns: tuple[str, ...]) -> bool:
    return any(
        relative.startswith(pattern.rstrip("/") + "/") if pattern.endswith("/") else fnmatch(relative, pattern)
        for pattern in patterns
    )


def _iter_files(root: Path, ignore_dirs: frozenset[str], gitignore: tuple[str, ...]) -> Iterator[Path]:
    if root.is_file():
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in ignore_dirs and not _is_ignored((Path(dirpath) / d).relative_to(root).as_posix() + "/", gitignore)
        )
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if not _is_ignored(path.relative_to(root).as_posix(), gitignore):
                yield path


def scan_path(
    root: str | os.PathLike[str],
    tags: Iterable[str] = DEFAULT_TAGS,
    ignore_dirs: Iterable[str] = DEFAULT_IGNORE_DIRS,
) -> list[Finding]:
    """Varre um arquivo ou diretório recursivamente."""
    tags = tuple(tags)
    ignore = frozenset(ignore_dirs)
    results: list[Finding] = []
    path_root = Path(root)
    patterns = _gitignore_patterns(path_root) if path_root.is_dir() else ()
    for file in _iter_files(path_root, ignore, patterns):
        results.extend(scan_file(file, tags))
    return results
