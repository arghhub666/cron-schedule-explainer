# Cron traps and worked examples

Reference for the Cron Schedule Explainer skill. All run dates below
were produced by `scripts/cron_explain.py` with the reference time
2026-12-19 12:00 (a Saturday) unless stated otherwise.

## The day-of-month OR day-of-week rule

When both day fields are restricted, a day matches if either field
matches. This is the documented behaviour of Vixie cron and the
daemons derived from it.

- `0 9 1 * 1` reads as "9am on the 1st, and also every Monday".
  Next runs from 2026-12-19: Mon 2026-12-21, Mon 2026-12-28,
  Fri 2027-01-01, Mon 2027-01-04, Mon 2027-01-11.
- To get "first Monday", run weekly and guard in the job:
  `0 9 * * 1` plus a check that the day of month is 7 or less.
- A field written as `*/2` counts as restricted even though it
  starts with a star in some implementations and not in others.
  When the distinction matters, write the list out in full.

## Dates that do not always exist

- `0 0 31 * *` runs Dec 31, Jan 31, then skips to Mar 31, May 31,
  Jul 31. Five months a year have no 31st.
- `0 0 29 2 *` runs only in leap years: 2028-02-29, then 2032-02-29.
- `0 0 31 4 *` never runs. April has 30 days. The script reports
  that no run exists in the next 8 years instead of guessing.

## Steps

- `*/15 9-17 * * MON-FRI` runs at :00, :15, :30, and :45 during
  hours 09 to 17 on weekdays. Note the last run of the day is 17:45,
  not 17:00, because the hour range includes 17 in full.
- `5/20 * * * *` means minutes 5, 25, and 45 of every hour. A step
  after a single number runs from that number to the field maximum.
- Steps restart at each field boundary. There is no "every 90
  minutes" in one line.

## Names, aliases, and Sunday

- `MON-FRI`, `JAN`, and mixed case names are accepted by most
  daemons. Numbers are safer in files that move between systems.
- Sunday is both 0 and 7. `0 0 * * 7` and `0 0 * * 0` are the same
  schedule.
- `@daily` is `0 0 * * *`, `@weekly` is `0 0 * * 0`, `@monthly` is
  `0 0 1 * *`. `@reboot` exists too but has no clock time; this
  skill cannot list runs for it.

## Time zones and daylight saving

- The expression has no zone. The daemon uses the machine's local
  time unless the crontab sets `CRON_TZ` where supported.
- Spring forward: in Europe/Berlin on 2026-03-29 the clock jumps
  02:00 to 03:00, so a daily 02:30 job has no wall-clock time that
  day. The script flags this when given `--tz Europe/Berlin`.
  Daemons differ: some skip the run, some run it right after the
  gap. Do not promise either without checking the daemon.
- Fall back: the repeated hour can mean a job runs twice. Vixie
  cron tries to run such jobs once; other schedulers may not.
- Practical fixes: schedule daily jobs outside 00:00-03:00 local,
  or keep the server on UTC and convert for the reader.

## Invalid expressions the script rejects

- `61 * * * *`: minute outside 0-59.
- `0 9 * * FRI-MON`: ranges do not wrap around the week.
- `0 0 * *`: four fields. A missing field shifts everything.
- Six fields: usually a seconds field from Quartz or a CI system.
  Standard cron will read the seconds as minutes and misbehave
  quietly, which is worse than an error.

## Checking your reading

1. Read the five fields out loud in order.
2. List the next five run dates with the script.
3. Check the list against weekends, month ends, and the next DST
   change in the machine's zone.
4. If both day fields are set, say the OR rule out loud to the user.
