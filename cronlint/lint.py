"""Crontab parsing, validation and schedule overlap detection."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .fields import FieldError, expand_field

FIELD_ORDER = ("minute", "hour", "day_of_month", "month", "day_of_week")

MACROS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}


@dataclass(frozen=True)
class Problem:
    line_no: int
    message: str


@dataclass(frozen=True)
class Entry:
    line_no: int
    command: str
    specs: tuple
    minutes: frozenset
    hours: frozenset
    days: frozenset
    months: frozenset
    weekdays: frozenset
    dom_restricted: bool
    dow_restricted: bool

    def matches(self, moment):
        if moment.minute not in self.minutes:
            return False
        if moment.hour not in self.hours:
            return False
        if moment.month not in self.months:
            return False
        day_ok = moment.day in self.days
        weekday_ok = (moment.weekday() + 1) % 7 in self.weekdays
        if self.dom_restricted and self.dow_restricted:
            return day_ok or weekday_ok
        return day_ok and weekday_ok


@dataclass(frozen=True)
class Overlap:
    first: int
    second: int
    count: int
    first_seen: datetime
    last_seen: datetime


def _build_entry(line_no, fields, command):
    expanded = {}
    for name, spec in zip(FIELD_ORDER, fields):
        expanded[name] = frozenset(expand_field(spec, name))
    return Entry(
        line_no=line_no,
        command=command,
        specs=tuple(fields),
        minutes=expanded["minute"],
        hours=expanded["hour"],
        days=expanded["day_of_month"],
        months=expanded["month"],
        weekdays=expanded["day_of_week"],
        dom_restricted=fields[2] not in ("*", "*/1"),
        dow_restricted=fields[4] not in ("*", "*/1"),
    )


def _parse_line(line_no, line):
    if line.startswith("@"):
        macro, _, command = line.partition(" ")
        spec_text = MACROS.get(macro.lower())
        if spec_text is None:
            raise ValueError(f"unknown macro {macro!r}")
        fields = spec_text.split()
    else:
        parts = line.split(None, 5)
        if len(parts) < 6:
            raise ValueError("expected five time fields followed by a command")
        fields = parts[:5]
        command = parts[5]
    if not command.strip():
        raise ValueError("missing command")
    return _build_entry(line_no, fields, command.strip())


def parse_crontab(text):
    """Parse crontab text into entries and per-line problems."""
    entries = []
    problems = []
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line.split(None, 1)[0]:
            continue
        try:
            entry = _parse_line(line_no, line)
        except (FieldError, ValueError) as exc:
            problems.append(Problem(line_no, str(exc)))
            continue
        entries.append(entry)
    return entries, problems


def find_overlaps(entries, start, window_minutes):
    """Simulate the window and return pairs that fire in the same minute."""
    if window_minutes < 1:
        raise ValueError("window must be at least one minute")
    cursor = start.replace(second=0, microsecond=0)
    seen = {}
    for offset in range(window_minutes):
        moment = cursor + timedelta(minutes=offset)
        firing = [entry for entry in entries if entry.matches(moment)]
        for left in range(len(firing)):
            for right in range(left + 1, len(firing)):
                key = (firing[left].line_no, firing[right].line_no)
                record = seen.get(key)
                if record is None:
                    seen[key] = {"count": 1, "first_seen": moment, "last_seen": moment}
                else:
                    record["count"] += 1
                    record["last_seen"] = moment
    return [
        Overlap(
            first=key[0],
            second=key[1],
            count=value["count"],
            first_seen=value["first_seen"],
            last_seen=value["last_seen"],
        )
        for key, value in sorted(seen.items())
    ]
