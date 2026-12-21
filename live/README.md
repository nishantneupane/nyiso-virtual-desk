# Live desk

_Rebuilt 2026-12-21 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 16 |
| Settled days | 14 |
| Consecutive clean days | 16 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-22: ok at 2026-12-21 11:20:38 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 14 | held-out 2024 to November 2026 |
| Net P&L | $28,110 |  |
| Net at the ladder's $0.50 charge | $19,717 |  |
| Gross P&L | $31,160 |  |
| Cleared MWh | 22,886 |  |
| Cleared MWh per day | 1,635 | 1,485 |
| Net P&L per cleared MWh | 1.23 | 0.88 |
| Hit rate, cleared steps | 67% |  |
| Hit rate, active days | 64% | 56% |
| Sharpe (annualised, sqrt 365) | 4.12 | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -100% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-22 | ok | yes | 2026-12 | 1584 | 12,911 | 257 |  |  |  |  |  |  |  |
| 2026-12-21 | ok | yes | 2026-12 | 1584 | 14,338 | 187 |  |  |  |  |  |  |  |
| 2026-12-20 | ok | yes | 2026-12 | 1448 | 11,346 | 213 | 1,606 | $-4,714 | $214 | $-4,928 | $-5,517 | 26% | 77% |
| 2026-12-19 | ok | yes | 2026-12 | 1584 | 12,867 | 277 | 1,756 | $7,778 | $234 | $7,544 | $6,900 | 93% | 86% |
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
| CAPITL | VL | 157 | 1,424 | $40 | 0.03 |
| CAPITL | VS | 132 | 800 | $2,069 | 2.59 |
| CENTRL | VL | 166 | 1,456 | $240 | 0.16 |
| CENTRL | VS | 137 | 813 | $1,102 | 1.36 |
| DUNWOD | VL | 113 | 1,045 | $1,516 | 1.45 |
| DUNWOD | VS | 170 | 996 | $1,505 | 1.51 |
| GENESE | VL | 159 | 1,450 | $4,095 | 2.82 |
| GENESE | VS | 157 | 930 | $700 | 0.75 |
| HUD VL | VL | 139 | 1,284 | $1,039 | 0.81 |
| HUD VL | VS | 150 | 930 | $2,438 | 2.62 |
| LONGIL | VL | 59 | 557 | $1,139 | 2.05 |
| LONGIL | VS | 166 | 752 | $1,954 | 2.60 |
| MHK VL | VL | 198 | 1,687 | $-953 | -0.56 |
| MHK VL | VS | 129 | 776 | $1,271 | 1.64 |
| MILLWD | VL | 120 | 1,101 | $1,462 | 1.33 |
| MILLWD | VS | 166 | 983 | $2,020 | 2.06 |
| N.Y.C. | VL | 105 | 974 | $705 | 0.72 |
| N.Y.C. | VS | 167 | 1,000 | $1,116 | 1.12 |
| NORTH | VL | 166 | 1,345 | $1,309 | 0.97 |
| NORTH | VS | 110 | 573 | $299 | 0.52 |
| WEST | VL | 129 | 1,142 | $2,973 | 2.60 |
| WEST | VS | 159 | 870 | $70 | 0.08 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 3,598 |
| Within $1 of the DA | 37% |
| Within $2 of the DA | 61% |
| Within $5 of the DA | 91% |
| Median distance in the money | $1.51/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 11.8% |
| Same, maximum zone-hour | 1000% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-22 | 2026-12-21 11:20:31 | 7.1 | ok | outside-cron | results 2026-12-22; settled 2026-12-20 |
| bids | 2026-12-22 | 2026-12-21 03:20:31 | 79.2 | ok | outside-cron | 1584 steps, 6,051 MW supply and 6,860 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-21 | 2026-12-20 12:40:29 | 3.1 | ok | outside-cron | nothing to do |
| results | 2026-12-21 | 2026-12-20 11:20:32 | 5.1 | ok | outside-cron | results 2026-12-21; settled 2026-12-19 |
| bids | 2026-12-21 | 2026-12-20 03:20:38 | 30.9 | ok | outside-cron | 1584 steps, 6,537 MW supply and 7,801 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-20 | 2026-12-19 12:40:31 | 2.7 | ok | outside-cron | nothing to do |
| results | 2026-12-20 | 2026-12-19 11:20:29 | 4.3 | ok | outside-cron | results 2026-12-20; settled 2026-12-18 |
| bids | 2026-12-20 | 2026-12-19 03:20:26 | 41.4 | ok | outside-cron | 1448 steps, 3,806 MW supply and 7,540 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-19 | 2026-12-18 12:40:29 | 2.3 | ok | outside-cron | nothing to do |
| results | 2026-12-19 | 2026-12-18 11:20:41 | 5.1 | ok | outside-cron | results 2026-12-19; settled 2026-12-17 |
| bids | 2026-12-19 | 2026-12-18 03:20:32 | 64.5 | ok | outside-cron | 1584 steps, 5,225 MW supply and 7,642 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-18 | 2026-12-17 12:40:28 | 1.7 | ok | outside-cron | nothing to do |
| results | 2026-12-18 | 2026-12-17 11:20:25 | 3.7 | ok | outside-cron | results 2026-12-18; settled 2026-12-16 |
| bids | 2026-12-18 | 2026-12-17 03:20:26 | 45.6 | ok | outside-cron | 1583 steps, 4,471 MW supply and 7,176 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-17 | 2026-12-16 12:40:25 | 1.9 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
