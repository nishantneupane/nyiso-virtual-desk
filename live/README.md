# Live desk

_Rebuilt 2026-12-08 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 3 |
| Settled days | 1 |
| Consecutive clean days | 3 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-09: ok at 2026-12-08 11:20:29 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 1 | held-out 2024 to November 2026 |
| Net P&L | $5,765 |  |
| Net at the ladder's $0.50 charge | $5,065 |  |
| Gross P&L | $6,019 |  |
| Cleared MWh | 1,908 |  |
| Cleared MWh per day | 1,908 | 1,485 |
| Net P&L per cleared MWh | 3.02 | 0.88 |
| Hit rate, cleared steps | 77% |  |
| Hit rate, active days | 100% | 56% |
| Sharpe (annualised, sqrt 365) | after 10 days (1 so far) | 1.50 |
| Max drawdown | $-0 | $225,543 |
| Worst day | $5,765 (2026-12-07) |  |
| Tail events' share of P&L | -22% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-09 | ok | yes | 2026-12 | 1582 | 12,656 | 199 |  |  |  |  |  |  |  |
| 2026-12-08 | ok | yes | 2026-12 | 1563 | 9,089 | 204 |  |  |  |  |  |  |  |
| 2026-12-07 | ok | yes | 2026-12 | 1584 | 12,990 | 253 | 1,908 | $6,019 | $254 | $5,765 | $5,065 | 77% | 92% |

## By zone and side, all settled days

| zone | side | steps | MWh | net | per MWh |
|---|---|---|---|---|---|
| CAPITL | VS | 13 | 86 | $-17 | -0.19 |
| CENTRL | VL | 8 | 64 | $355 | 5.53 |
| CENTRL | VS | 8 | 80 | $-163 | -2.04 |
| DUNWOD | VL | 1 | 10 | $18 | 1.81 |
| DUNWOD | VS | 17 | 101 | $73 | 0.72 |
| GENESE | VL | 38 | 351 | $2,922 | 8.32 |
| HUD VL | VS | 18 | 119 | $77 | 0.64 |
| LONGIL | VS | 17 | 90 | $5 | 0.06 |
| MHK VL | VS | 29 | 187 | $459 | 2.46 |
| MILLWD | VS | 21 | 138 | $-59 | -0.43 |
| N.Y.C. | VL | 3 | 28 | $-35 | -1.24 |
| N.Y.C. | VS | 14 | 102 | $-110 | -1.08 |
| NORTH | VS | 17 | 116 | $-63 | -0.55 |
| WEST | VL | 46 | 414 | $2,221 | 5.37 |
| WEST | VS | 3 | 21 | $81 | 3.78 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 656 |
| Within $1 of the DA | 32% |
| Within $2 of the DA | 54% |
| Within $5 of the DA | 84% |
| Median distance in the money | $1.82/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 9.9% |
| Same, maximum zone-hour | 250% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-09 | 2026-12-08 11:20:25 | 3.9 | ok | outside-cron | results 2026-12-09; settled 2026-12-07 |
| bids | 2026-12-09 | 2026-12-08 03:20:23 | 19.3 | ok | outside-cron | 1582 steps, 5,325 MW supply and 7,331 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-08 | 2026-12-07 13:42:53 | 3.4 | ok | workflow_dispatch | results 2026-12-07; results 2026-12-08 |
| bids | 2026-12-08 | 2026-12-07 03:20:24 | 15.8 | ok | outside-cron | 1563 steps, 2,447 MW supply and 6,642 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| bids | 2026-12-07 | 2026-12-06 03:20:22 | 14.9 | ok | outside-cron | 1584 steps, 5,428 MW supply and 7,563 MW load summed over hours; model 2026-12; feeds ok 9/9 |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
