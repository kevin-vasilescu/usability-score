"""Command line interface for ``usescore``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import __version__
from .analysis import sus_result, tlx_result
from .io import DataError, load_sus, load_tlx
from .render import FORMATS, render, to_text
from .sample import write_sample


def _confidence(text: str) -> float:
    value = float(text)
    if not 0 < value < 1:
        raise argparse.ArgumentTypeError("must be strictly between 0 and 1")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="usescore", description="Score SUS and NASA-TLX questionnaires.")
    parser.add_argument("--version", action="version", version=f"usescore {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sus", "tlx"):
        p = sub.add_parser(name, help=f"score a {name.upper()} CSV file")
        p.add_argument("file", type=Path)
        p.add_argument("--confidence", type=_confidence, default=0.95)
        p.add_argument("--format", choices=FORMATS, default="text")
        p.add_argument("--out", type=Path)
        if name == "sus":
            p.add_argument("--benchmark", type=float, default=68.0)
            p.add_argument("--fail-below", type=float)
    v = sub.add_parser("validate", help="validate a CSV file")
    v.add_argument("file", type=Path)
    v.add_argument("--kind", choices=("sus", "tlx"), required=True)
    s = sub.add_parser("sample", help="write synthetic sample data")
    s.add_argument("--seed", type=int, default=42)
    s.add_argument("--out", type=Path, required=True)
    return parser


def _emit(result: dict[str, Any], fmt: str, out: Path | None) -> None:
    if out is None:
        sys.stdout.write(render(result, fmt))
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(render(result, fmt if fmt != "text" else "md").encode("utf-8"))
    sys.stdout.write(to_text(result))
    sys.stdout.write(f"Report written to {out}\n")


def _run(args: argparse.Namespace) -> int:
    if args.command == "sample":
        for path in write_sample(args.out, args.seed):
            print(f"wrote {path}")
        return 0
    if args.command == "validate":
        entries = (load_sus if args.kind == "sus" else load_tlx)(args.file)
        print(f"{args.file}: {len(entries)} rows valid")
        return 0
    if args.command == "sus":
        result = sus_result(load_sus(args.file), args.benchmark, args.confidence)
        _emit(result, args.format, args.out)
        if args.fail_below is None:
            return 0
        groups = [n for n in result["summaries"] if n != "all"] or ["all"]
        low = [n for n in groups if result["summaries"][n]["mean"] < args.fail_below]
        return 3 if low else 0
    _emit(tlx_result(load_tlx(args.file), args.confidence), args.format, args.out)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return the exit code (0 ok, 1 data, 2 usage, 3 below threshold)."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    try:
        return _run(args)
    except DataError as exc:
        for problem in exc.problems:
            print(f"error: {problem}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
