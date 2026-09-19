# cronlint

cronlint reads a crontab file, validates each time field, and simulates a window of
minutes to show which jobs fire at the same moment. It is meant for reviewing
hand-maintained crontabs before they reach a production host.

## Quick start

```sh
python -m cronlint.cli crontab.txt --window 60
```

The command prints one line per problem and one line per overlapping pair, then
exits with a status that fits a shell pipeline.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `path` | required | crontab file to inspect |
| `--window N` | `60` | minutes simulated from the start time |
| `--start ISO` | now | simulation start, seconds are dropped |
| `--json` | off | emit a JSON document instead of text |
| `--help` | - | usage summary |

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | no invalid fields and no overlaps |
| `1` | at least one problem or overlap |
| `2` | unreadable file or bad flag value |

## Sample input

```
0 2 * * * /usr/local/bin/rotate --keep 14
30 2 * * * /usr/local/bin/rotate --keep 7
*/15 * * * * /usr/local/bin/heartbeat
0 3 * * 8 /usr/local/bin/bad-field
```

## Sample output

```
line 4: value outside 0..7 in day_of_week field: '8'
overlap: lines 1 and 3 fire together 1 time(s), first at 2024-05-01T02:00
```

## How it works

Fields are expanded to integer sets, and named months and weekdays are accepted.
Day-of-month and day-of-week follow the classic rule: when both are restricted a
job fires if either matches. Every minute in the window is tested against each
entry, and co-firing pairs are counted with their first and last shared minute.

## Tests

```sh
python -m unittest discover -s tests
```
