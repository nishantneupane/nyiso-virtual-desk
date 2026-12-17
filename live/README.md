# Live desk

_Rebuilt 2026-12-17 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 12 |
| Settled days | 10 |
| Consecutive clean days | 12 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-18: ok at 2026-12-17 11:20:29 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 10 | held-out 2024 to November 2026 |
| Net P&L | $17,001 |  |
| Net at the ladder's $0.50 charge | $10,950 |  |
| Gross P&L | $19,201 |  |
| Cleared MWh | 16,500 |  |
| Cleared MWh per day | 1,650 | 1,485 |
| Net P&L per cleared MWh | 1.03 | 0.88 |
| Hit rate, cleared steps | 67% |  |
| Hit rate, active days | 70% | 56% |
| Sharpe (annualised, sqrt 365) | 3.12 | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -151% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-18 | ok | yes | 2026-12 | 1583 | 11,648 | 210 |  |  |  |  |  |  |  |
| 2026-12-17 | ok | yes | 2026-12 | 1576 | 11,805 | 273 |  |  |  |  |  |  |  |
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
| CAPITL | VL | 101 | 932 | $2,008 | 2.15 |
| CAPITL | VS | 85 | 534 | $139 | 0.26 |
| CENTRL | VL | 118 | 1,032 | $1,589 | 1.54 |
| CENTRL | VS | 83 | 501 | $-1,067 | -2.13 |
| DUNWOD | VL | 91 | 858 | $2,070 | 2.41 |
| DUNWOD | VS | 106 | 648 | $-913 | -1.41 |
| GENESE | VL | 123 | 1,121 | $4,847 | 4.32 |
| GENESE | VS | 101 | 591 | $-1,633 | -2.76 |
| HUD VL | VL | 99 | 941 | $2,274 | 2.42 |
| HUD VL | VS | 102 | 672 | $543 | 0.81 |
| LONGIL | VL | 55 | 525 | $1,342 | 2.56 |
| LONGIL | VS | 110 | 567 | $324 | 0.57 |
| MHK VL | VL | 127 | 1,104 | $1,439 | 1.30 |
| MHK VL | VS | 91 | 576 | $-145 | -0.25 |
| MILLWD | VL | 98 | 913 | $2,060 | 2.26 |
| MILLWD | VS | 106 | 676 | $-204 | -0.30 |
| N.Y.C. | VL | 86 | 816 | $1,333 | 1.63 |
| N.Y.C. | VS | 113 | 717 | $-833 | -1.16 |
| NORTH | VL | 125 | 1,010 | $2,330 | 2.31 |
| NORTH | VS | 71 | 402 | $-884 | -2.20 |
| WEST | VL | 105 | 927 | $3,325 | 3.59 |
| WEST | VS | 85 | 438 | $-2,942 | -6.72 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 2,664 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 59% |
| Within $5 of the DA | 89% |
| Median distance in the money | $1.55/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 11.6% |
| Same, maximum zone-hour | 1000% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-18 | 2026-12-17 11:20:25 | 3.7 | ok | outside-cron | results 2026-12-18; settled 2026-12-16 |
| bids | 2026-12-18 | 2026-12-17 03:20:26 | 45.6 | ok | outside-cron | 1583 steps, 4,471 MW supply and 7,176 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-17 | 2026-12-16 12:40:25 | 1.9 | ok | outside-cron | nothing to do |
| results | 2026-12-17 | 2026-12-16 11:20:25 | 4.0 | ok | outside-cron | results 2026-12-17; settled 2026-12-15 |
| bids | 2026-12-17 | 2026-12-16 03:20:24 | 156.0 | ok | outside-cron | 1576 steps, 4,802 MW supply and 7,003 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-16 | 2026-12-15 12:40:29 | 3.9 | ok | outside-cron | nothing to do |
| results | 2026-12-16 | 2026-12-15 11:20:42 | 4.4 | ok | outside-cron | results 2026-12-16; settled 2026-12-14 |
| bids | 2026-12-16 | 2026-12-15 03:20:32 | 66.9 | ok | outside-cron | 1584 steps, 5,904 MW supply and 7,073 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-15 | 2026-12-14 12:40:24 | 1.6 | ok | outside-cron | nothing to do |
| results | 2026-12-15 | 2026-12-14 11:20:27 | 5.0 | ok | outside-cron | results 2026-12-15; settled 2026-12-13 |
| bids | 2026-12-15 | 2026-12-14 03:20:27 | 59.9 | ok | outside-cron | 1584 steps, 5,807 MW supply and 7,202 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-14 | 2026-12-13 12:40:24 | 1.7 | ok | outside-cron | nothing to do |
| results | 2026-12-14 | 2026-12-13 11:20:26 | 5.6 | ok | outside-cron | results 2026-12-14; settled 2026-12-12 |
| bids | 2026-12-14 | 2026-12-13 03:20:22 | 19.5 | ok | outside-cron | 1584 steps, 6,176 MW supply and 7,626 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-13 | 2026-12-12 12:40:24 | 1.4 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
