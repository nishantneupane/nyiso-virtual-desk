# Live desk

_Rebuilt 2026-12-10 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 5 |
| Settled days | 3 |
| Consecutive clean days | 5 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-11: ok at 2026-12-10 11:20:29 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 3 | held-out 2024 to November 2026 |
| Net P&L | $-17,614 |  |
| Net at the ladder's $0.50 charge | $-19,263 |  |
| Gross P&L | $-17,015 |  |
| Cleared MWh | 4,495 |  |
| Cleared MWh per day | 1,498 | 1,485 |
| Net P&L per cleared MWh | -3.92 | 0.88 |
| Hit rate, cleared steps | 53% |  |
| Hit rate, active days | 33% | 56% |
| Sharpe (annualised, sqrt 365) | after 10 days (3 so far) | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | 128% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-11 | ok | yes | 2026-12 | 1584 | 13,959 | 160 |  |  |  |  |  |  |  |
| 2026-12-10 | ok | yes | 2026-12 | 1580 | 13,115 | 262 |  |  |  |  |  |  |  |
| 2026-12-09 | ok | yes | 2026-12 | 1582 | 12,656 | 199 | 1,382 | $-20,051 | $184 | $-20,235 | $-20,742 | 38% | 82% |
| 2026-12-08 | ok | yes | 2026-12 | 1563 | 9,089 | 204 | 1,206 | $-2,983 | $161 | $-3,144 | $-3,586 | 37% | 87% |
| 2026-12-07 | ok | yes | 2026-12 | 1584 | 12,990 | 253 | 1,908 | $6,019 | $254 | $5,765 | $5,065 | 77% | 92% |

## By zone and side, all settled days

| zone | side | steps | MWh | net | per MWh |
|---|---|---|---|---|---|
| CAPITL | VL | 28 | 244 | $-442 | -1.81 |
| CAPITL | VS | 18 | 94 | $-954 | -10.17 |
| CENTRL | VL | 39 | 318 | $-122 | -0.39 |
| CENTRL | VS | 24 | 112 | $-1,831 | -16.33 |
| DUNWOD | VL | 27 | 248 | $-782 | -3.15 |
| DUNWOD | VS | 27 | 125 | $-1,962 | -15.69 |
| GENESE | VL | 51 | 457 | $2,783 | 6.09 |
| GENESE | VS | 24 | 46 | $-1,998 | -43.14 |
| HUD VL | VL | 29 | 269 | $-584 | -2.17 |
| HUD VL | VS | 24 | 128 | $-776 | -6.04 |
| LONGIL | VL | 15 | 139 | $-425 | -3.05 |
| LONGIL | VS | 21 | 99 | $-412 | -4.17 |
| MHK VL | VL | 40 | 317 | $-914 | -2.88 |
| MHK VL | VS | 33 | 196 | $-1,448 | -7.37 |
| MILLWD | VL | 27 | 236 | $-770 | -3.26 |
| MILLWD | VS | 31 | 170 | $-2,127 | -12.50 |
| N.Y.C. | VL | 27 | 258 | $-828 | -3.21 |
| N.Y.C. | VS | 24 | 120 | $-918 | -7.68 |
| NORTH | VL | 33 | 216 | $-375 | -1.74 |
| NORTH | VS | 24 | 129 | $-1,830 | -14.17 |
| WEST | VL | 51 | 456 | $2,198 | 4.82 |
| WEST | VS | 39 | 117 | $-3,097 | -26.40 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 1,078 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 61% |
| Within $5 of the DA | 90% |
| Median distance in the money | $1.50/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 12.4% |
| Same, maximum zone-hour | 710% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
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
| bids | 2026-12-07 | 2026-12-06 03:20:22 | 14.9 | ok | outside-cron | 1584 steps, 5,428 MW supply and 7,563 MW load summed over hours; model 2026-12; feeds ok 9/9 |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
