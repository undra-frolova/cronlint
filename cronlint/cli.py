"""Command line entry point for cronlint."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .lint import find_overlaps, parse_crontab


def build_parser():
    parser = argparse.ArgumentParser(
        prog="cronlint",
        description="Report invalid cron fields and schedules that fire together.",
    )
    parser.add_argument("path", type=Path, help="crontab file to inspect")
    parser.add_argument(
        "--window",
        type=int,
        default=60,
        help="minutes of schedule to simulate (default: 60)",
    )
    parser.add_argument("--start", default=None, help="ISO timestamp used as simulation start")
    parser.add_argument("--json", action="store_true", help="emit machine readable output")
    return parser


def _start_time(text):
    if not text:
        return datetime.now().replace(second=0, microsecond=0)
    return datetime.fromisoformat(text).replace(second=0, microsecond=0)


def _payload(path, entries, problems, overlaps, window):
    return {
        "path": str(path),
        "window": window,
        "entries": len(entries),
        "problems": [{"line": item.line_no, "message": item.message} for item in problems],
        "overlaps": [
            {
                "lines": [item.first, item.second],
                "count": item.count,
                "first_seen": item.first_seen.isoformat(timespec="minutes"),
            }
            for item in overlaps
        ],
    }


def _render_text(payload):
    lines = [f"cronlint: {payload['entries']} entries in {payload['path']}"]
    for problem in payload["problems"]:
        lines.append(f"line {problem['line']}: {problem['message']}")
    for overlap in payload["overlaps"]:
        lines.append(
            "overlap: lines {0} and {1} fire together {2} time(s), first at {3}".format(
                overlap["lines"][0],
                overlap["lines"][1],
                overlap["count"],
                overlap["first_seen"],
            )
        )
    if not payload["problems"] and not payload["overlaps"]:
        lines.append("no problems found")
    return "\n".join(lines)


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.window < 1:
        print("cronlint: --window must be at least 1", file=sys.stderr)
        return 2
    try:
        text = args.path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"cronlint: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2
    try:
        start = _start_time(args.start)
    except ValueError:
        print(f"cronlint: cannot parse --start value {args.start!r}", file=sys.stderr)
        return 2
    entries, problems = parse_crontab(text)
    overlaps = find_overlaps(entries, start, args.window)
    payload = _payload(args.path, entries, problems, overlaps, args.window)
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(_render_text(payload))
    return 0 if not payload["problems"] and not payload["overlaps"] else 1
