# Live desk

_Rebuilt 2026-12-09 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 4 |
| Settled days | 2 |
| Consecutive clean days | 4 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-10: ok at 2026-12-09 11:20:30 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 2 | held-out 2024 to November 2026 |
| Net P&L | $2,621 |  |
| Net at the ladder's $0.50 charge | $1,479 |  |
| Gross P&L | $3,036 |  |
| Cleared MWh | 3,114 |  |
| Cleared MWh per day | 1,557 | 1,485 |
| Net P&L per cleared MWh | 0.84 | 0.88 |
| Hit rate, cleared steps | 59% |  |
| Hit rate, active days | 50% | 56% |
| Sharpe (annualised, sqrt 365) | after 10 days (2 so far) | 1.50 |
| Max drawdown | $3,144 | $225,543 |
| Worst day | $-3,144 (2026-12-08) |  |
| Tail events' share of P&L | -131% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-10 | ok | yes | 2026-12 | 1580 | 13,115 | 262 |  |  |  |  |  |  |  |
| 2026-12-09 | ok | yes | 2026-12 | 1582 | 12,656 | 199 |  |  |  |  |  |  |  |
| 2026-12-08 | ok | yes | 2026-12 | 1563 | 9,089 | 204 | 1,206 | $-2,983 | $161 | $-3,144 | $-3,586 | 37% | 87% |
| 2026-12-07 | ok | yes | 2026-12 | 1584 | 12,990 | 253 | 1,908 | $6,019 | $254 | $5,765 | $5,065 | 77% | 92% |

## By zone and side, all settled days

| zone | side | steps | MWh | net | per MWh |
|---|---|---|---|---|---|
| CAPITL | VL | 10 | 78 | $-250 | -3.19 |
| CAPITL | VS | 15 | 89 | $9 | 0.10 |
| CENTRL | VL | 19 | 156 | $21 | 0.14 |
| CENTRL | VS | 20 | 98 | $-21 | -0.21 |
| DUNWOD | VL | 17 | 154 | $-606 | -3.93 |
| DUNWOD | VS | 20 | 105 | $120 | 1.14 |
| GENESE | VL | 39 | 358 | $2,913 | 8.13 |
| GENESE | VS | 19 | 30 | $254 | 8.60 |
| HUD VL | VL | 16 | 141 | $-477 | -3.38 |
| HUD VL | VS | 20 | 122 | $104 | 0.85 |
| LONGIL | VL | 9 | 81 | $-313 | -3.86 |
| LONGIL | VS | 17 | 90 | $5 | 0.06 |
| MHK VL | VL | 19 | 143 | $-669 | -4.69 |
| MHK VL | VS | 29 | 187 | $459 | 2.46 |
| MILLWD | VL | 17 | 145 | $-602 | -4.15 |
| MILLWD | VS | 23 | 140 | $-33 | -0.24 |
| N.Y.C. | VL | 18 | 171 | $-683 | -4.00 |
| N.Y.C. | VS | 18 | 108 | $-45 | -0.42 |
| NORTH | VL | 15 | 95 | $-381 | -4.00 |
| NORTH | VS | 20 | 120 | $-35 | -0.29 |
| WEST | VL | 46 | 414 | $2,221 | 5.37 |
| WEST | VS | 31 | 90 | $630 | 6.98 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 918 |
| Within $1 of the DA | 33% |
| Within $2 of the DA | 58% |
| Within $5 of the DA | 89% |
| Median distance in the money | $1.64/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 11.9% |
| Same, maximum zone-hour | 250% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-10 | 2026-12-09 11:20:25 | 5.3 | ok | outside-cron | results 2026-12-10; settled 2026-12-08 |
| bids | 2026-12-10 | 2026-12-09 03:20:26 | 41.2 | ok | outside-cron | 1580 steps, 5,915 MW supply and 7,200 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-09 | 2026-12-08 12:40:25 | 1.3 | ok | outside-cron | nothing to do |
| results | 2026-12-09 | 2026-12-08 11:20:25 | 3.9 | ok | outside-cron | results 2026-12-09; settled 2026-12-07 |
| bids | 2026-12-09 | 2026-12-08 03:20:23 | 19.3 | ok | outside-cron | 1582 steps, 5,325 MW supply and 7,331 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-08 | 2026-12-07 13:42:53 | 3.4 | ok | workflow_dispatch | results 2026-12-07; results 2026-12-08 |
| bids | 2026-12-08 | 2026-12-07 03:20:24 | 15.8 | ok | outside-cron | 1563 steps, 2,447 MW supply and 6,642 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| bids | 2026-12-07 | 2026-12-06 03:20:22 | 14.9 | ok | outside-cron | 1584 steps, 5,428 MW supply and 7,563 MW load summed over hours; model 2026-12; feeds ok 9/9 |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
