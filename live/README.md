# Live desk

_Rebuilt 2026-12-02 15:34 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | none yet |
| Operating days with a sheet | 0 |
| Settled days | 0 |
| Consecutive clean days | 0 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | none recorded |
| Last run | none |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

No operating day has been bid yet. The bids workflow runs at 03:30 ET and commits `bids/YYYY-MM-DD.csv` for the next operating day; the results workflow records the day-ahead results at 11:30 ET and settles the day before.

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
