# Cron Schedule Explainer

[![CI](https://github.com/arghhub666/cron-schedule-explainer/actions/workflows/ci.yml/badge.svg)](https://github.com/arghhub666/cron-schedule-explainer/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![Agensi](https://img.shields.io/badge/Agensi-free_skill-7c3aed)](https://agensi.io/skills/cron-schedule-explainer)

A free AI-agent skill that reads a cron expression and explains it in
plain words, with the next run dates listed so you can check the
reading against real calendar days. It also works the other way:
describe a schedule like "weekdays at 7:30" and get the expression,
verified by its run dates before it is handed over.

It warns about the traps that bite people. When both day-of-month and
day-of-week are set, standard cron runs when either matches, so
`0 9 1 * 1` is not "the first Monday". Day 31 skips five months a
year, February 29 is leap years only, and a 02:30 job can fall into
a daylight saving gap. A small Python script is included so the run
dates are computed, not guessed.

## Try it

The skill is free on Agensi:
https://agensi.io/skills/cron-schedule-explainer

## Example

`0 9 1 * 1` from Saturday 2026-12-19 runs Mon 2026-12-21,
Mon 2026-12-28, Fri 2027-01-01, Mon 2027-01-04, and Mon 2027-01-11,
all at 09:00. The January 1 run is the giveaway: it is the 1st of
the month, not a Monday.

## Honest limits

This covers standard 5-field cron, as on most Linux systems. Quartz,
systemd timers, and cloud schedulers differ in syntax and rules. An
expression carries no time zone, so the zone of the machine matters,
and what a specific daemon does inside a daylight saving gap varies.
The skill reads and writes expressions; it does not edit your
crontab.

## What's inside

This repository contains the complete free skill package:

- `SKILL.md`
- `scripts/cron_explain.py`
- `references/traps.md`
- `LICENSE` - MIT License
- `.github/workflows/ci.yml` - automated checks that run on every push

The same skill is also listed for free on Agensi: https://agensi.io/skills/cron-schedule-explainer

## License

[MIT](LICENSE). Copyright (c) 2026 ARGH.
