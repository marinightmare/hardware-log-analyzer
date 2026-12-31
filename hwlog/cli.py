"""Command-line interface for hardware log analysis."""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from .analyzer import DEFAULT, analyze, compile_rules
from .reporting import write_reports


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Classify hardware validation evidence"
    )
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--rules", type=Path, help="Trusted JSON category rules")
    parser.add_argument(
        "--severity",
        default="",
        choices=["INFO", "WARNING", "ERROR", "CRITICAL", "UNKNOWN"],
    )
    parser.add_argument("--query", default="")
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args(argv)
    if not 0 <= args.limit <= 100_000:
        parser.error("--limit must be between 0 and 100000")
    try:
        raw = (
            json.loads(args.rules.read_text(encoding="utf-8"))
            if args.rules
            else DEFAULT
        )
        result = analyze(
            args.inputs, compile_rules(raw), args.limit, args.severity, args.query
        )
        result["source_mode"] = "synthetic" if args.synthetic else "user-supplied"
        result["note"] = (
            f"Source: {result['source_mode']}. Categories are triage leads. "
            "Detail rows follow input order and may be capped."
        )
        write_reports(
            args.out,
            "Hardware Log Analyzer",
            result,
            ["source", "line", "timestamp", "severity", "code", "category", "message"],
            result["rows"],
        )
    except (OSError, ValueError, csv.Error, re.error) as exc:
        print(f"Analysis failed: {exc}", file=sys.stderr)
        return 2
    print(f"{result['summary']['events']} events. Dashboard: {args.out / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
