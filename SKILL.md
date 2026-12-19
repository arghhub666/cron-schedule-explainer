---
name: cron-schedule-explainer
description: Explain a standard 5-field cron expression in plain words, list its next run times from a reference time, build an expression from a schedule the user describes, and flag the traps that bite people, such as the day-of-month OR day-of-week rule, time zones, and daylight saving gaps. Use when someone pastes a crontab line, asks when a job will run, or wants a schedule written as cron.
---

# Cron Schedule Explainer

Cron expressions are short and easy to misread. `0 9 1 * 1` looks like
"9am on the first Monday" and is not. This skill reads an expression
field by field, says in plain words when it runs, lists the next run
times with arithmetic instead of a guess, and warns about the parts
that usually surprise people. It also works the other way: describe
the schedule, get the expression, then check it by listing its runs.

## When to use this

- Someone pastes a crontab line and asks what it does.
- Someone asks when a job will next run, or whether it runs on
  weekends, holidays, or the 31st.
- Someone describes a schedule ("every weekday at 7:30") and wants
  the expression.
- A job ran at an unexpected time and the expression needs checking.

## The five fields

```
minute  hour  day-of-month  month  day-of-week
0-59    0-23  1-31          1-12   0-7 (0 and 7 are Sunday)
```

Each field accepts `*` (every value), a single number, a list
(`1,15,30`), a range (`9-17`), and a step (`*/15`, `9-17/2`).
Month and weekday fields also accept three-letter names: `JAN`,
`MON`. Common aliases: `@hourly`, `@daily`, `@weekly`, `@monthly`,
`@yearly`. Standard cron has no seconds field and no year field; a
6-field expression usually comes from a different scheduler (Quartz,
some CI systems) and must not be pasted into a crontab as-is.

## Step 1: Explain and list the next runs

Use the included script so the dates are exact:

```bash
python3 scripts/cron_explain.py "30 7 * * 1-5" --from 2026-12-19T12:00
python3 scripts/cron_explain.py "15 3 * * *" --tz Europe/Berlin
```

It prints a plain-words reading, any warnings, and the next five run
times after the reference time (`--count` changes how many, `--from`
sets the reference, `--tz` takes an IANA time zone name). It needs
nothing beyond Python 3. Always show the user at least the next three
run dates, not just the reading. Dates catch misreadings that words
hide, especially around month ends and weekends.

If you cannot run the script, work the fields by hand and say so.
Never invent run dates.

## Step 2: Build an expression from a described schedule

Translate, then verify by listing runs with the script before you
hand it over. Common shapes:

| Schedule | Expression |
| --- | --- |
| Every day at 07:30 | `30 7 * * *` |
| Weekdays at 07:30 | `30 7 * * 1-5` |
| Every Monday at 09:00 | `0 9 * * 1` |
| Every 15 minutes | `*/15 * * * *` |
| Every 15 minutes, 9 to 5, weekdays | `*/15 9-17 * * 1-5` |
| First day of the month at midnight | `0 0 1 * *` |
| Twice a day, 06:00 and 18:00 | `0 6,18 * * *` |
| Every Sunday at 03:15 | `15 3 * * 0` |

Ask which time zone the schedule is meant in. A crontab runs in the
server's local time unless the file sets `CRON_TZ` (supported by
cronie and some others, not everywhere). "7:30" on a UTC server is
not 7:30 at home.

Some schedules cron cannot express directly. Say so instead of
faking them:

- "Last day of the month": no field for it. Run daily and have the
  job check, or use a scheduler that supports `L`.
- "First Monday of the month": the day fields combine with OR, not
  AND (see below). Run on Mondays and check the date in the job.
- "Every 90 minutes": steps restart each hour, so `*/90` is invalid
  in the minute field. Use two lines or a different scheduler.
- "Weekdays except holidays": cron knows nothing about holidays.

## The traps to check every time

1. **Day-of-month OR day-of-week.** When both fields are restricted
   (neither is `*`), standard cron runs when either matches.
   `0 9 1 * 1` runs at 09:00 on the 1st of every month and on every
   Monday. It does not mean the first Monday. The script warns about
   this; pass the warning on in your own words.
2. **Time zone.** The expression carries no zone. Confirm the zone
   the machine uses before promising a clock time, and convert
   explicitly when the user means their local time.
3. **Daylight saving.** On the spring-forward day, a 02:30 job may
   not exist; on the fall-back day, a 01:30 job may run twice or
   once depending on the cron implementation. The script marks
   nonexistent wall-clock times when you pass `--tz`. For jobs that
   must run once a day, pick a time outside 00:00-03:00 or run the
   server in UTC.
4. **Short months.** Day 29, 30, and 31 do not exist every month.
   `0 0 31 * *` skips five months a year. February 29 runs only in
   leap years.
5. **Every minute overlaps.** `* * * * *` starts a new copy each
   minute. If the job can take longer, it needs a lock (for example
   `flock -n`) or a longer interval.
6. **Ranges do not wrap.** `FRI-MON` and `22-2` are invalid. Write
   two ranges or a list: `5,6,0,1` and `22,23,0,1,2`.
7. **Sunday is 0 or 7.** Both work in standard cron. Pick one and
   stay consistent so the next reader is not confused.

More worked examples and edge cases are in
[references/traps.md](references/traps.md).

## Example

Input: "What does `0 9 1 * 1` do? I wanted the first Monday at 9."

Output: It does not do that. Both day fields are set, so cron runs
when either matches: 09:00 on the 1st of every month and 09:00 on
every Monday. From Saturday 2026-12-19, the next runs are Monday
2026-12-21, Monday 2026-12-28, Friday 2027-01-01, then Mondays
2027-01-04 and 2027-01-11. Standard cron cannot say "first Monday"
on its own. Run `0 9 * * 1` and have the job exit unless the date is
the 7th or earlier, or use a scheduler with an `L`/nth-weekday
syntax if yours supports it.

## Honest limits

- This covers standard 5-field cron (Vixie cron and close relatives,
  as on most Linux systems). Quartz, systemd timers, GitHub Actions,
  and cloud schedulers differ in syntax and in the day-field rule;
  check their documentation before applying this reading there.
- The script lists wall-clock times in the zone you give it. What a
  specific cron daemon does inside a DST gap or overlap varies; the
  script flags the gap, it does not decide the daemon's behaviour.
- It reads and writes expressions. It does not install, edit, or run
  anyone's crontab, and it cannot see the machine the job lives on.
- Run times assume the machine is on and its clock is right. Cron
  does not catch up missed runs after downtime; that is what
  anacron or systemd's `Persistent=` is for.

## Troubleshooting

- **"It ran on the wrong day."** Check trap 1 first, then the
  server time zone. List the next five runs and compare with what
  the user expected.
- **"It never runs."** Check for an impossible date (April 31),
  a range that wraps, or a 6-field expression pasted into a
  5-field crontab. The script rejects out-of-range values and
  backwards ranges with the reason.
- **"It runs twice."** Fall-back DST hour, or the same line in two
  crontabs (user and root, or a leftover from an old deploy).
- **"It runs an hour off."** Server in UTC, user thinking local, or
  a DST change since the schedule was written.
- **"The dates look right but nothing happens."** The expression is
  probably fine; the problem is elsewhere. Check the command path,
  file permissions, and cron's mail or log output. This skill only
  vouches for the schedule, not the command after it.
