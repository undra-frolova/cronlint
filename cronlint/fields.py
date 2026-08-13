"""Expansion of the five cron time fields into integer sets."""

from __future__ import annotations

MONTH_NAMES = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

WEEKDAY_NAMES = {
    "sun": 0,
    "mon": 1,
    "tue": 2,
    "wed": 3,
    "thu": 4,
    "fri": 5,
    "sat": 6,
}

FIELD_BOUNDS = {
    "minute": (0, 59),
    "hour": (0, 23),
    "day_of_month": (1, 31),
    "month": (1, 12),
    "day_of_week": (0, 7),
}

FIELD_NAMES = {"month": MONTH_NAMES, "day_of_week": WEEKDAY_NAMES}


class FieldError(ValueError):
    """Raised when a single cron field cannot be interpreted."""


def _to_int(text, names, field_name):
    key = text.strip().lower()
    if not key:
        raise FieldError(f"missing value in {field_name} field")
    if key in names:
        return names[key]
    try:
        return int(key, 10)
    except ValueError as exc:
        raise FieldError(f"unrecognised value {text!r} in {field_name} field") from exc


def _expand_part(part, field_name, low, high, names):
    if not part:
        raise FieldError(f"empty list item in {field_name} field")
    step = 1
    body = part
    if "/" in part:
        body, _, step_text = part.partition("/")
        step = _to_int(step_text, {}, field_name)
        if step < 1:
            raise FieldError(f"step must be positive in {field_name} field: {part!r}")
    if body == "*":
        start, end = low, high
    elif "-" in body:
        start_text, _, end_text = body.partition("-")
        start = _to_int(start_text, names, field_name)
        end = _to_int(end_text, names, field_name)
    else:
        start = _to_int(body, names, field_name)
        end = high if "/" in part else start
    if start < low or end > high:
        raise FieldError(f"value outside {low}..{high} in {field_name} field: {part!r}")
    if start > end:
        raise FieldError(f"reversed range in {field_name} field: {part!r}")
    return set(range(start, end + 1, step))


def expand_field(spec, field_name):
    """Return the set of integers a single cron field expands to."""
    low, high = FIELD_BOUNDS[field_name]
    names = FIELD_NAMES.get(field_name, {})
    values = set()
    for part in spec.split(","):
        values.update(_expand_part(part, field_name, low, high, names))
    if field_name == "day_of_week" and 7 in values:
        values.discard(7)
        values.add(0)
    return values
