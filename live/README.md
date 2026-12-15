# Live desk

_Rebuilt 2026-12-15 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 10 |
| Settled days | 8 |
| Consecutive clean days | 10 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-16: ok at 2026-12-15 11:20:47 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 8 | held-out 2024 to November 2026 |
| Net P&L | $18,992 |  |
| Net at the ladder's $0.50 charge | $13,675 |  |
| Gross P&L | $20,925 |  |
| Cleared MWh | 14,500 |  |
| Cleared MWh per day | 1,813 | 1,485 |
| Net P&L per cleared MWh | 1.31 | 0.88 |
| Hit rate, cleared steps | 69% |  |
| Hit rate, active days | 75% | 56% |
| Sharpe (annualised, sqrt 365) | after 10 days (8 so far) | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -119% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-16 | ok | yes | 2026-12 | 1584 | 12,976 | 140 |  |  |  |  |  |  |  |
| 2026-12-15 | ok | yes | 2026-12 | 1584 | 13,009 | 138 |  |  |  |  |  |  |  |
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
| CAPITL | VL | 91 | 842 | $2,161 | 2.57 |
| CAPITL | VS | 78 | 492 | $87 | 0.18 |
| CENTRL | VL | 97 | 867 | $2,172 | 2.51 |
| CENTRL | VS | 77 | 468 | $-1,080 | -2.31 |
| DUNWOD | VL | 84 | 791 | $2,030 | 2.57 |
| DUNWOD | VS | 89 | 543 | $-775 | -1.43 |
| GENESE | VL | 103 | 954 | $4,911 | 5.15 |
| GENESE | VS | 92 | 546 | $-1,729 | -3.17 |
| HUD VL | VL | 90 | 856 | $2,395 | 2.80 |
| HUD VL | VS | 87 | 575 | $479 | 0.83 |
| LONGIL | VL | 52 | 497 | $1,479 | 2.97 |
| LONGIL | VS | 90 | 478 | $232 | 0.49 |
| MHK VL | VL | 105 | 933 | $1,970 | 2.11 |
| MHK VL | VS | 82 | 522 | $-284 | -0.54 |
| MILLWD | VL | 89 | 828 | $2,169 | 2.62 |
| MILLWD | VS | 96 | 610 | $-413 | -0.68 |
| N.Y.C. | VL | 76 | 729 | $1,327 | 1.82 |
| N.Y.C. | VS | 96 | 594 | $-437 | -0.74 |
| NORTH | VL | 104 | 858 | $2,797 | 3.26 |
| NORTH | VS | 61 | 350 | $-962 | -2.74 |
| WEST | VL | 84 | 757 | $3,498 | 4.62 |
| WEST | VS | 80 | 409 | $-3,034 | -7.41 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 2,181 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 60% |
| Within $5 of the DA | 91% |
| Median distance in the money | $1.54/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 12.3% |
| Same, maximum zone-hour | 710% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-16 | 2026-12-15 11:20:42 | 4.4 | ok | outside-cron | results 2026-12-16; settled 2026-12-14 |
| bids | 2026-12-16 | 2026-12-15 03:20:32 | 66.9 | ok | outside-cron | 1584 steps, 5,904 MW supply and 7,073 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-15 | 2026-12-14 12:40:24 | 1.6 | ok | outside-cron | nothing to do |
| results | 2026-12-15 | 2026-12-14 11:20:27 | 5.0 | ok | outside-cron | results 2026-12-15; settled 2026-12-13 |
| bids | 2026-12-15 | 2026-12-14 03:20:27 | 59.9 | ok | outside-cron | 1584 steps, 5,807 MW supply and 7,202 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-14 | 2026-12-13 12:40:24 | 1.7 | ok | outside-cron | nothing to do |
| results | 2026-12-14 | 2026-12-13 11:20:26 | 5.6 | ok | outside-cron | results 2026-12-14; settled 2026-12-12 |
| bids | 2026-12-14 | 2026-12-13 03:20:22 | 19.5 | ok | outside-cron | 1584 steps, 6,176 MW supply and 7,626 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-13 | 2026-12-12 12:40:24 | 1.4 | ok | outside-cron | nothing to do |
| results | 2026-12-13 | 2026-12-12 11:20:22 | 4.6 | ok | outside-cron | results 2026-12-13; settled 2026-12-11 |
| bids | 2026-12-13 | 2026-12-12 03:20:24 | 20.3 | ok | outside-cron | 1584 steps, 6,316 MW supply and 7,853 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-12 | 2026-12-11 12:40:27 | 2.0 | ok | outside-cron | nothing to do |
| results | 2026-12-12 | 2026-12-11 11:20:27 | 4.6 | ok | outside-cron | results 2026-12-12; settled 2026-12-10 |
| bids | 2026-12-12 | 2026-12-11 03:20:26 | 19.8 | ok | outside-cron | 1584 steps, 6,699 MW supply and 7,729 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-11 | 2026-12-10 12:40:26 | 2.3 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
