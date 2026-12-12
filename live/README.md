# Live desk

_Rebuilt 2026-12-12 11:20 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 7 |
| Settled days | 5 |
| Consecutive clean days | 7 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | bids for 2026-12-13: ok at 2026-12-12 03:20:44 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 5 | held-out 2024 to November 2026 |
| Net P&L | $-11,423 |  |
| Net at the ladder's $0.50 charge | $-14,339 |  |
| Gross P&L | $-10,363 |  |
| Cleared MWh | 7,951 |  |
| Cleared MWh per day | 1,590 | 1,485 |
| Net P&L per cleared MWh | -1.44 | 0.88 |
| Hit rate, cleared steps | 62% |  |
| Hit rate, active days | 60% | 56% |
| Sharpe (annualised, sqrt 365) | after 10 days (5 so far) | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | 193% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-13 | ok | yes | 2026-12 | 1584 | 14,170 | 313 |  |  |  |  |  |  |  |
| 2026-12-12 | ok | yes | 2026-12 | 1584 | 14,428 | 194 |  |  |  |  |  |  |  |
| 2026-12-11 | ok | yes | 2026-12 | 1584 | 13,959 | 160 | 1,094 | $2,616 | $146 | $2,470 | $2,068 | 69% | 92% |
| 2026-12-10 | ok | yes | 2026-12 | 1580 | 13,115 | 262 | 2,362 | $4,036 | $315 | $3,721 | $2,855 | 79% | 88% |
| 2026-12-09 | ok | yes | 2026-12 | 1582 | 12,656 | 199 | 1,382 | $-20,051 | $184 | $-20,235 | $-20,742 | 38% | 82% |
| 2026-12-08 | ok | yes | 2026-12 | 1563 | 9,089 | 204 | 1,206 | $-2,983 | $161 | $-3,144 | $-3,586 | 37% | 87% |
| 2026-12-07 | ok | yes | 2026-12 | 1584 | 12,990 | 253 | 1,908 | $6,019 | $254 | $5,765 | $5,065 | 77% | 92% |

## By zone and side, all settled days

| zone | side | steps | MWh | net | per MWh |
|---|---|---|---|---|---|
| CAPITL | VL | 55 | 490 | $-35 | -0.07 |
| CAPITL | VS | 34 | 197 | $-790 | -4.00 |
| CENTRL | VL | 67 | 570 | $154 | 0.27 |
| CENTRL | VS | 28 | 144 | $-1,843 | -12.85 |
| DUNWOD | VL | 55 | 502 | $-291 | -0.58 |
| DUNWOD | VS | 43 | 219 | $-1,705 | -7.80 |
| GENESE | VL | 76 | 684 | $2,994 | 4.38 |
| GENESE | VS | 50 | 234 | $-2,108 | -9.01 |
| HUD VL | VL | 60 | 557 | $141 | 0.25 |
| HUD VL | VS | 39 | 233 | $-530 | -2.28 |
| LONGIL | VL | 32 | 298 | $-156 | -0.52 |
| LONGIL | VS | 45 | 262 | $42 | 0.16 |
| MHK VL | VL | 66 | 551 | $-154 | -0.28 |
| MHK VL | VS | 36 | 212 | $-1,417 | -6.69 |
| MILLWD | VL | 57 | 510 | $-236 | -0.46 |
| MILLWD | VS | 44 | 253 | $-1,864 | -7.37 |
| N.Y.C. | VL | 55 | 519 | $-396 | -0.76 |
| N.Y.C. | VS | 51 | 299 | $-606 | -2.02 |
| NORTH | VL | 53 | 378 | $27 | 0.07 |
| NORTH | VS | 26 | 134 | $-1,775 | -13.24 |
| WEST | VL | 67 | 588 | $2,223 | 3.78 |
| WEST | VS | 39 | 117 | $-3,097 | -26.40 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 1,585 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 61% |
| Within $5 of the DA | 91% |
| Median distance in the money | $1.52/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 12.8% |
| Same, maximum zone-hour | 710% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| bids | 2026-12-13 | 2026-12-12 03:20:24 | 20.3 | ok | outside-cron | 1584 steps, 6,316 MW supply and 7,853 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-12 | 2026-12-11 12:40:27 | 2.0 | ok | outside-cron | nothing to do |
| results | 2026-12-12 | 2026-12-11 11:20:27 | 4.6 | ok | outside-cron | results 2026-12-12; settled 2026-12-10 |
| bids | 2026-12-12 | 2026-12-11 03:20:26 | 19.8 | ok | outside-cron | 1584 steps, 6,699 MW supply and 7,729 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-11 | 2026-12-10 12:40:26 | 2.3 | ok | outside-cron | nothing to do |
| results | 2026-12-11 | 2026-12-10 11:20:25 | 4.3 | ok | outside-cron | results 2026-12-11; settled 2026-12-09 |
| bids | 2026-12-11 | 2026-12-10 03:20:40 | 37.6 | ok | outside-cron | 1584 steps, 6,332 MW supply and 7,628 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-10 | 2026-12-09 12:40:26 | 1.5 | ok | outside-cron | nothing to do |
| results | 2026-12-10 | 2026-12-09 11:20:25 | 5.3 | ok | outside-cron | results 2026-12-10; settled 2026-12-08 |
| bids | 2026-12-10 | 2026-12-09 03:20:26 | 41.2 | ok | outside-cron | 1580 steps, 5,915 MW supply and 7,200 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-09 | 2026-12-08 12:40:25 | 1.3 | ok | outside-cron | nothing to do |
| results | 2026-12-09 | 2026-12-08 11:20:25 | 3.9 | ok | outside-cron | results 2026-12-09; settled 2026-12-07 |
| bids | 2026-12-09 | 2026-12-08 03:20:23 | 19.3 | ok | outside-cron | 1582 steps, 5,325 MW supply and 7,331 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-08 | 2026-12-07 13:42:53 | 3.4 | ok | workflow_dispatch | results 2026-12-07; results 2026-12-08 |
| bids | 2026-12-08 | 2026-12-07 03:20:24 | 15.8 | ok | outside-cron | 1563 steps, 2,447 MW supply and 6,642 MW load summed over hours; model 2026-12; feeds ok 9/9 |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
