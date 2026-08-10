# cronlint

cronlint reads a crontab file, validates each time field, and simulates a window of
minutes to show which jobs fire at the same moment.

```sh
python -m cronlint.cli crontab.txt --window 60
```
