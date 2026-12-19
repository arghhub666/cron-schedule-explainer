#!/usr/bin/env python3
"""Explain a standard 5-field cron expression and list its next run times.

Standard library only. Usage:
    python3 cron_explain.py "30 7 * * 1-5"
    python3 cron_explain.py "0 0 29 2 *" --from 2026-12-19T12:00 --count 3
    python3 cron_explain.py "15 3 * * *" --tz Europe/Berlin

Day-of-month / day-of-week rule (Vixie cron, used by most Linux systems):
when both fields are restricted, a day matches if EITHER field matches.
When one field is *, the other one decides alone.
"""

import argparse
import sys
from datetime import datetime, timedelta

MONTHS = {n: i + 1 for i, n in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
     "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}
MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]
WEEKDAYS = {n: i for i, n in enumerate(
    ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"])}
WEEKDAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday",
                 "Thursday", "Friday", "Saturday"]

ALIASES = {
    "@hourly": "0 * * * *",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@weekly": "0 0 * * 0",
    "@monthly": "0 0 1 * *",
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
}

# field name, min, max, name table or None
FIELDS = [
    ("minute", 0, 59, None),
    ("hour", 0, 23, None),
    ("day of month", 1, 31, None),
    ("month", 1, 12, MONTHS),
    ("day of week", 0, 7, WEEKDAYS),
]


class CronError(ValueError):
    pass


def parse_field(text, name, lo, hi, names):
    """Return (set of values, is_star)."""
    is_star = text.startswith("*")
    values = set()
    for part in text.split(","):
        if not part:
            raise CronError(f"empty item in {name} field: {text!r}")
        step = 1
        if "/" in part:
            part, _, step_text = part.partition("/")
            try:
                step = int(step_text)
            except ValueError:
                raise CronError(f"bad step in {name} field: {step_text!r}")
            if step < 1:
                raise CronError(f"step must be at least 1 in {name} field")
        if part == "*":
            start, end = lo, hi
        elif "-" in part:
            a, _, b = part.partition("-")
            start = _value(a, name, lo, hi, names)
            end = _value(b, name, lo, hi, names)
            if start > end:
                raise CronError(
                    f"range {a}-{b} in {name} field runs backwards; "
                    "cron does not wrap ranges")
        else:
            start = _value(part, name, lo, hi, names)
            end = hi if step > 1 else start
        values.update(range(start, end + 1, step))
    if name == "day of week" and 7 in values:
        values.discard(7)
        values.add(0)
    return values, is_star


def _value(token, name, lo, hi, names):
    if names and token.upper() in names:
        return names[token.upper()]
    try:
        v = int(token)
    except ValueError:
        raise CronError(f"cannot read {token!r} in {name} field")
    if not lo <= v <= hi:
        raise CronError(f"{v} is outside {lo}-{hi} for {name}")
    return v


class Cron:
    def __init__(self, expr):
        expr = expr.strip()
        if expr.lower() in ALIASES:
            expr = ALIASES[expr.lower()]
        parts = expr.split()
        if len(parts) != 5:
            raise CronError(
                f"expected 5 fields (minute hour day-of-month month "
                f"day-of-week), got {len(parts)}: {expr!r}. "
                "A 6-field expression usually has a seconds field first, "
                "which standard cron does not support.")
        self.expr = expr
        self.raw = parts
        parsed = [parse_field(p, *spec) for p, spec in zip(parts, FIELDS)]
        (self.minutes, _), (self.hours, _), (self.dom, self.dom_star), \
            (self.months, _), (self.dow, self.dow_star) = parsed

    def day_matches(self, day):
        if day.month not in self.months:
            return False
        dom_ok = day.day in self.dom
        # Python weekday(): Mon=0..Sun=6. Cron: Sun=0..Sat=6.
        cron_dow = (day.weekday() + 1) % 7
        dow_ok = cron_dow in self.dow
        if self.dom_star and self.dow_star:
            return True
        if self.dom_star:
            return dow_ok
        if self.dow_star:
            return dom_ok
        return dom_ok or dow_ok  # both restricted: OR, the classic trap

    def next_runs(self, after, count):
        """Run times strictly after `after` (naive or aware datetime)."""
        runs = []
        day = after.date()
        times = sorted((h, m) for h in self.hours for m in self.minutes)
        # 8 years of days covers Feb 29 across a non-leap century year gap
        # only partially; 366*8 is a safe practical bound.
        for _ in range(366 * 8):
            if self.day_matches(day):
                for h, m in times:
                    candidate = datetime(day.year, day.month, day.day, h, m,
                                         tzinfo=after.tzinfo)
                    if candidate > after:
                        runs.append(candidate)
                        if len(runs) == count:
                            return runs
            day += timedelta(days=1)
        return runs

    def warnings(self):
        out = []
        if not self.dom_star and not self.dow_star:
            out.append(
                "Both day-of-month and day-of-week are set. Standard cron "
                "runs when EITHER matches, not when both do. "
                f"\"{self.expr}\" does not mean what most people first read.")
        if self.dom == {31} and self.months == set(range(1, 13)):
            out.append("Day 31 does not exist in February, April, June, "
                       "September, or November, so those months are skipped.")
        if self.dom and min(self.dom) >= 29 and self.months == {2}:
            out.append("Late February dates only exist in some years; "
                       "February 29 runs only in leap years.")
        if self.minutes == set(range(60)) and self.hours == set(range(24)):
            out.append("This runs every minute. Make sure that is intended; "
                       "a job that takes longer than a minute will overlap "
                       "with itself unless it locks.")
        return out

    def explain(self):
        mins = _describe(self.minutes, 0, 59, lambda v: f":{v:02d}")
        hours = _describe(self.hours, 0, 23, lambda v: f"{v:02d}")
        if len(self.minutes) == 1 and len(self.hours) == 1:
            when = f"at {next(iter(self.hours)):02d}:{next(iter(self.minutes)):02d}"
        elif len(self.minutes) == 1:
            when = f"at minute {next(iter(self.minutes))} past hours {hours}"
        elif self.hours == set(range(24)):
            when = f"at minutes {mins} of every hour"
        else:
            when = f"at minutes {mins} during hours {hours}"

        if self.dom_star and self.dow_star:
            days = "every day"
        elif self.dom_star:
            days = "on " + _names(self.dow, WEEKDAY_NAMES)
        elif self.dow_star:
            days = "on day " + _describe(self.dom, 1, 31, str) + " of the month"
        else:
            days = ("on day " + _describe(self.dom, 1, 31, str) +
                    " of the month OR on " + _names(self.dow, WEEKDAY_NAMES) +
                    " (either one triggers it)")

        months = ""
        if self.months != set(range(1, 13)):
            months = ", in " + _names({m - 1 for m in self.months}, MONTH_NAMES)
        return f"Runs {when}, {days}{months}."


def _describe(values, lo, hi, fmt):
    if values == set(range(lo, hi + 1)):
        return "every value"
    vals = sorted(values)
    # compress consecutive runs
    parts, start, prev = [], vals[0], vals[0]
    for v in vals[1:] + [None]:
        if v is not None and v == prev + 1:
            prev = v
            continue
        parts.append(fmt(start) if start == prev else f"{fmt(start)}-{fmt(prev)}")
        if v is not None:
            start = prev = v
    if len(parts) > 1:
        return ", ".join(parts[:-1]) + " and " + parts[-1]
    return parts[0]


def _names(values, table):
    vals = sorted(values)
    if len(vals) > 2 and vals == list(range(vals[0], vals[-1] + 1)):
        return f"{table[vals[0]]} to {table[vals[-1]]}"
    names = [table[v] for v in vals]
    if len(names) > 1:
        return ", ".join(names[:-1]) + " and " + names[-1]
    return names[0]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("expression", help='cron expression, e.g. "30 7 * * 1-5"')
    ap.add_argument("--from", dest="start", default=None,
                    help="reference time, ISO format (default: now)")
    ap.add_argument("--count", type=int, default=5,
                    help="how many next runs to list (default 5)")
    ap.add_argument("--tz", default=None,
                    help="IANA time zone name, e.g. Europe/Berlin")
    args = ap.parse_args(argv)

    try:
        cron = Cron(args.expression)
    except CronError as e:
        print(f"Invalid expression: {e}", file=sys.stderr)
        return 1

    tz = None
    if args.tz:
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo(args.tz)
        except Exception:
            print(f"Unknown time zone: {args.tz}", file=sys.stderr)
            return 1

    if args.start:
        try:
            start = datetime.fromisoformat(args.start)
        except ValueError:
            print(f"Cannot read --from time: {args.start!r}", file=sys.stderr)
            return 1
        if tz and start.tzinfo is None:
            start = start.replace(tzinfo=tz)
    else:
        start = datetime.now(tz)

    print(cron.explain())
    for w in cron.warnings():
        print(f"Warning: {w}")
    runs = cron.next_runs(start.replace(second=0, microsecond=0), args.count)
    if not runs:
        print("No run found in the next 8 years. Check the date fields: "
              "for example, April 31 never happens.")
        return 0
    print(f"Next {len(runs)} runs after {start:%Y-%m-%d %H:%M}"
          + (f" ({args.tz})" if args.tz else "") + ":")
    for r in runs:
        note = ""
        if r.tzinfo is not None:
            from datetime import timezone
            back = r.astimezone(timezone.utc).astimezone(r.tzinfo)
            if (back.hour, back.minute) != (r.hour, r.minute):
                note = "  (this wall-clock time does not exist: DST gap)"
        print(f"  {r:%Y-%m-%d %H:%M}  {WEEKDAY_NAMES[(r.weekday() + 1) % 7]}{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
