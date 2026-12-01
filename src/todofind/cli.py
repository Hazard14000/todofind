"""Interface de linha de comando do todofind."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from typing import Sequence

from . import __version__
from .scanner import DEFAULT_TAGS, scan_path

TAG_COLORS = ("31", "33", "35", "36", "34", "32")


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
        "--format",
        choices=("text", "json"),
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

    findings = scan_path(args.path, tags)

    if args.format == "json":
        payload = [f.__dict__ for f in findings]
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif args.summary:
        counts = Counter(f.tag for f in findings)
        for tag in tags:
            print(f"{tag}: {counts.get(tag, 0)}")
        print(f"total: {len(findings)}")
    else:
        colors = dict(zip(tags, TAG_COLORS, strict=False))
        use_color = sys.stdout.isatty()
        for f in findings:
            suffix = f" {f.text}" if f.text else ""
            tag = f.tag
            if use_color:
                tag = f"\033[{colors.get(f.tag, '37')}m{tag}\033[0m"
            print(f"{f.path}:{f.line}: [{tag}]{suffix}")

    if args.fail_on_found and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
