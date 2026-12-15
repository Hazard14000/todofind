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
from .scanner import DEFAULT_TAGS, scan_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todofind",
        description="Encontra comentários TODO/FIXME/HACK em um projeto.",
    )
    parser.add_argument("path", nargs="?", default=".", help="arquivo ou pasta (padrão: .)")
    parser.add_argument(
        "-t",
        "--tags",
        default=",".join(DEFAULT_TAGS),
        help="marcadores separados por vírgula (padrão: %(default)s)",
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
    tags = [t.strip().upper() for t in args.tags.split(",") if t.strip()]
    if not tags:
        print("erro: nenhum marcador informado", file=sys.stderr)
        return 2

    if not Path(args.path).exists():
        print(f"erro: caminho não encontrado: {args.path}", file=sys.stderr)
        return 2

    findings = scan_path(args.path, tags, ignore_case=args.ignore_case)

    if args.format == "json":
        if args.summary:
            counts = Counter(f.tag for f in findings)
            payload = {tag: counts.get(tag, 0) for tag in tags}
            payload["total"] = len(findings)
        else:
            payload = [f.__dict__ for f in findings]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif args.format == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("path", "line", "tag", "text"))
        writer.writerows((f.path, f.line, f.tag, f.text) for f in findings)
    elif args.summary:
        counts = Counter(f.tag for f in findings)
        for tag in tags:
            print(f"{tag}: {counts.get(tag, 0)}")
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
