# Live desk

_Rebuilt 2026-12-07 13:42 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 2 |
| Settled days | 0 |
| Consecutive clean days | 2 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | bids for 2026-12-08: ok at 2026-12-07 03:20:40 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-08 | ok | yes | 2026-12 | 1563 | 9,089 | 204 |  |  |  |  |  |  |  |
| 2026-12-07 | ok | yes | 2026-12 | 1584 | 12,990 | 253 |  |  |  |  |  |  |  |

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 457 |
| Within $1 of the DA | 31% |
| Within $2 of the DA | 50% |
| Within $5 of the DA | 82% |
| Median distance in the money | $1.96/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 9.9% |
| Same, maximum zone-hour | 250% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| bids | 2026-12-08 | 2026-12-07 03:20:24 | 15.8 | ok | outside-cron | 1563 steps, 2,447 MW supply and 6,642 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| bids | 2026-12-07 | 2026-12-06 03:20:22 | 14.9 | ok | outside-cron | 1584 steps, 5,428 MW supply and 7,563 MW load summed over hours; model 2026-12; feeds ok 9/9 |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
