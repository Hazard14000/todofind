"""Interface de linha de comando do todofind."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Sequence

from . import __version__
from .config import load_config
from .scanner import DEFAULT_IGNORE_DIRS, DEFAULT_TAGS, scan_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todofind",
        description="Encontra comentários TODO/FIXME/HACK em um projeto.",
    )
    parser.add_argument("path", nargs="?", default=".", help="arquivo ou pasta (padrão: .)")
    parser.add_argument(
        "-t",
        "--tags",
        default=None,
        help=f"marcadores separados por vírgula (padrão: {','.join(DEFAULT_TAGS)})",
    )
    parser.add_argument(
        "-i",
        "--ignore-case",
        action="store_true",
        help="ignora maiúsculas/minúsculas ao buscar marcadores (a saída mostra o marcador em maiúsculas)",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "csv"),
        default="text",
        help="formato de saída (padrão: text)",
    )
    parser.add_argument("--summary", action="store_true", help="mostra só a contagem por marcador")
    parser.add_argument(
        "--fail-on-found",
        action="store_true",
        help="sai com código 1 se algo for encontrado (útil em CI)",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = load_config(args.path)

    if args.tags is not None:
        tags = [t.strip().upper() for t in args.tags.split(",") if t.strip()]
    elif config.tags is not None:
        tags = list(config.tags)
    else:
        tags = list(DEFAULT_TAGS)

    if not tags:
        print("erro: nenhum marcador informado", file=sys.stderr)
        return 2

    if not Path(args.path).exists():
        print(f"erro: caminho não encontrado: {args.path}", file=sys.stderr)
        return 2

    ignore_dirs = (
        DEFAULT_IGNORE_DIRS | frozenset(config.ignore_dirs)
        if config.ignore_dirs
        else DEFAULT_IGNORE_DIRS
    )

    findings = scan_path(
        args.path, tags, ignore_dirs=ignore_dirs, ignore_case=args.ignore_case
    )

    if args.summary:
        counts = Counter(f.tag for f in findings)
        summary = {tag: counts[tag] for tag in tags}
        summary["total"] = len(findings)

    if args.format == "json":
        payload = summary if args.summary else [f.__dict__ for f in findings]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        if args.summary:
            writer.writerow(("tag", "count"))
            writer.writerows(summary.items())
        else:
            writer.writerow(("path", "line", "tag", "text"))
            writer.writerows((f.path, f.line, f.tag, f.text) for f in findings)
    elif args.summary:
        for tag in tags:
            print(f"{tag}: {summary[tag]}")
        print(f"total: {len(findings)}")
    else:
        for f in findings:
            suffix = f" {f.text}" if f.text else ""
            print(f"{f.path}:{f.line}: [{f.tag}]{suffix}")

    if args.fail_on_found and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
