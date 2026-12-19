# Live desk

_Rebuilt 2026-12-19 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 14 |
| Settled days | 12 |
| Consecutive clean days | 14 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-20: ok at 2026-12-19 11:20:33 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 12 | held-out 2024 to November 2026 |
| Net P&L | $25,493 |  |
| Net at the ladder's $0.50 charge | $18,334 |  |
| Gross P&L | $28,096 |  |
| Cleared MWh | 19,524 |  |
| Cleared MWh per day | 1,627 | 1,485 |
| Net P&L per cleared MWh | 1.31 | 0.88 |
| Hit rate, cleared steps | 67% |  |
| Hit rate, active days | 67% | 56% |
| Sharpe (annualised, sqrt 365) | 4.16 | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -103% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-20 | ok | yes | 2026-12 | 1448 | 11,346 | 213 |  |  |  |  |  |  |  |
| 2026-12-19 | ok | yes | 2026-12 | 1584 | 12,867 | 277 |  |  |  |  |  |  |  |
| 2026-12-18 | ok | yes | 2026-12 | 1583 | 11,648 | 210 | 1,636 | $-969 | $218 | $-1,188 | $-1,788 | 44% | 100% |
| 2026-12-17 | ok | yes | 2026-12 | 1576 | 11,805 | 273 | 1,388 | $9,865 | $185 | $9,680 | $9,171 | 88% | 96% |
| 2026-12-16 | ok | yes | 2026-12 | 1584 | 12,976 | 140 | 1,067 | $-3,990 | $142 | $-4,133 | $-4,524 | 19% | 79% |
| 2026-12-15 | ok | yes | 2026-12 | 1584 | 13,009 | 138 | 933 | $2,265 | $124 | $2,141 | $1,799 | 86% | 100% |
| 2026-12-14 | ok | yes | 2026-12 | 1584 | 13,802 | 318 | 2,122 | $9,261 | $283 | $8,978 | $8,200 | 74% | 99% |
| 2026-12-13 | ok | yes | 2026-12 | 1584 | 14,170 | 313 | 3,011 | $21,141 | $401 | $20,740 | $19,636 | 92% | 78% |
| 2026-12-12 | ok | yes | 2026-12 | 1584 | 14,428 | 194 | 1,417 | $886 | $189 | $697 | $178 | 64% | 98% |
| 2026-12-11 | ok | yes | 2026-12 | 1584 | 13,959 | 160 | 1,094 | $2,616 | $146 | $2,470 | $2,068 | 69% | 92% |
| 2026-12-10 | ok | yes | 2026-12 | 1580 | 13,115 | 262 | 2,362 | $4,036 | $315 | $3,721 | $2,855 | 79% | 88% |
| 2026-12-09 | ok | yes | 2026-12 | 1582 | 12,656 | 199 | 1,382 | $-20,051 | $184 | $-20,235 | $-20,742 | 38% | 82% |
| 2026-12-08 | ok | yes | 2026-12 | 1563 | 9,089 | 204 | 1,206 | $-2,983 | $161 | $-3,144 | $-3,586 | 37% | 87% |
| 2026-12-07 | ok | yes | 2026-12 | 1584 | 12,990 | 253 | 1,908 | $6,019 | $254 | $5,765 | $5,065 | 77% | 92% |

## By zone and side, all settled days

| zone | side | steps | MWh | net | per MWh |
|---|---|---|---|---|---|
| CAPITL | VL | 126 | 1,150 | $1,676 | 1.46 |
| CAPITL | VS | 108 | 652 | $1,324 | 2.03 |
| CENTRL | VL | 146 | 1,287 | $1,118 | 0.87 |
| CENTRL | VS | 109 | 619 | $79 | 0.13 |
| DUNWOD | VL | 103 | 954 | $1,908 | 2.00 |
| DUNWOD | VS | 134 | 781 | $216 | 0.28 |
| GENESE | VL | 146 | 1,332 | $4,617 | 3.47 |
| GENESE | VS | 127 | 712 | $-469 | -0.66 |
| HUD VL | VL | 119 | 1,110 | $1,978 | 1.78 |
| HUD VL | VS | 128 | 796 | $1,700 | 2.14 |
| LONGIL | VL | 56 | 532 | $1,301 | 2.45 |
| LONGIL | VS | 140 | 660 | $1,196 | 1.81 |
| MHK VL | VL | 160 | 1,377 | $877 | 0.64 |
| MHK VL | VS | 108 | 657 | $684 | 1.04 |
| MILLWD | VL | 109 | 998 | $1,905 | 1.91 |
| MILLWD | VS | 137 | 821 | $1,034 | 1.26 |
| N.Y.C. | VL | 97 | 904 | $1,047 | 1.16 |
| N.Y.C. | VS | 131 | 797 | $-83 | -0.10 |
| NORTH | VL | 146 | 1,182 | $2,018 | 1.71 |
| NORTH | VS | 91 | 478 | $-108 | -0.23 |
| WEST | VL | 128 | 1,133 | $3,014 | 2.66 |
| WEST | VS | 115 | 590 | $-1,538 | -2.61 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 3,154 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 59% |
| Within $5 of the DA | 90% |
| Median distance in the money | $1.56/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 11.7% |
| Same, maximum zone-hour | 1000% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-20 | 2026-12-19 11:20:29 | 4.3 | ok | outside-cron | results 2026-12-20; settled 2026-12-18 |
| bids | 2026-12-20 | 2026-12-19 03:20:26 | 41.4 | ok | outside-cron | 1448 steps, 3,806 MW supply and 7,540 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-19 | 2026-12-18 12:40:29 | 2.3 | ok | outside-cron | nothing to do |
| results | 2026-12-19 | 2026-12-18 11:20:41 | 5.1 | ok | outside-cron | results 2026-12-19; settled 2026-12-17 |
| bids | 2026-12-19 | 2026-12-18 03:20:32 | 64.5 | ok | outside-cron | 1584 steps, 5,225 MW supply and 7,642 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-18 | 2026-12-17 12:40:28 | 1.7 | ok | outside-cron | nothing to do |
| results | 2026-12-18 | 2026-12-17 11:20:25 | 3.7 | ok | outside-cron | results 2026-12-18; settled 2026-12-16 |
| bids | 2026-12-18 | 2026-12-17 03:20:26 | 45.6 | ok | outside-cron | 1583 steps, 4,471 MW supply and 7,176 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-17 | 2026-12-16 12:40:25 | 1.9 | ok | outside-cron | nothing to do |
| results | 2026-12-17 | 2026-12-16 11:20:25 | 4.0 | ok | outside-cron | results 2026-12-17; settled 2026-12-15 |
| bids | 2026-12-17 | 2026-12-16 03:20:24 | 156.0 | ok | outside-cron | 1576 steps, 4,802 MW supply and 7,003 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-16 | 2026-12-15 12:40:29 | 3.9 | ok | outside-cron | nothing to do |
| results | 2026-12-16 | 2026-12-15 11:20:42 | 4.4 | ok | outside-cron | results 2026-12-16; settled 2026-12-14 |
| bids | 2026-12-16 | 2026-12-15 03:20:32 | 66.9 | ok | outside-cron | 1584 steps, 5,904 MW supply and 7,073 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-15 | 2026-12-14 12:40:24 | 1.6 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
