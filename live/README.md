# Live desk

_Rebuilt 2026-12-30 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 25 |
| Settled days | 23 |
| Consecutive clean days | 25 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-31: ok at 2026-12-30 11:20:33 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 23 | held-out 2024 to November 2026 |
| Net P&L | $10,583 |  |
| Net at the ladder's $0.50 charge | $-3,596 |  |
| Gross P&L | $15,738 |  |
| Cleared MWh | 38,666 |  |
| Cleared MWh per day | 1,681 | 1,485 |
| Net P&L per cleared MWh | 0.27 | 0.88 |
| Hit rate, cleared steps | 61% |  |
| Hit rate, active days | 57% | 56% |
| Sharpe (annualised, sqrt 365) | 1.12 | 1.50 |
| Max drawdown | $30,007 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -566% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | ok | yes | 2026-12 | 1551 | 12,336 | 186 |  |  |  |  |  |  |  |
| 2026-12-30 | ok | yes | 2026-12 | 1551 | 13,135 | 401 |  |  |  |  |  |  |  |
| 2026-12-29 | ok | yes | 2026-12 | 1584 | 12,956 | 220 | 1,711 | $3,583 | $228 | $3,355 | $2,728 | 80% | 100% |
| 2026-12-28 | ok | yes | 2026-12 | 1584 | 12,322 | 200 | 1,607 | $1,999 | $214 | $1,785 | $1,196 | 62% | 99% |
| 2026-12-27 | ok | yes | 2026-12 | 1584 | 12,348 | 442 | 3,082 | $2,824 | $411 | $2,413 | $1,283 | 76% | 94% |
| 2026-12-26 | ok | yes | 2026-12 | 1573 | 10,477 | 173 | 1,038 | $-5,656 | $138 | $-5,795 | $-6,175 | 47% | 65% |
| 2026-12-25 | ok | yes | 2026-12 | 1584 | 13,805 | 162 | 1,334 | $-6,956 | $178 | $-7,134 | $-7,623 | 18% | 62% |
| 2026-12-24 | ok | yes | 2026-12 | 1584 | 12,784 | 196 | 1,324 | $-6,669 | $176 | $-6,846 | $-7,331 | 38% | 67% |
| 2026-12-23 | ok | yes | 2026-12 | 1584 | 14,465 | 256 | 2,166 | $-2,152 | $289 | $-2,441 | $-3,235 | 57% | 67% |
| 2026-12-22 | ok | yes | 2026-12 | 1584 | 12,911 | 257 | 1,972 | $-4,422 | $263 | $-4,684 | $-5,407 | 13% | 93% |
| 2026-12-21 | ok | yes | 2026-12 | 1584 | 14,338 | 187 | 1,546 | $2,025 | $206 | $1,819 | $1,252 | 60% | 81% |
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
| CAPITL | VL | 273 | 2,466 | $-1,969 | -0.80 |
| CAPITL | VS | 190 | 1,231 | $3,678 | 2.99 |
| CENTRL | VL | 346 | 2,906 | $-6,004 | -2.07 |
| CENTRL | VS | 209 | 1,308 | $2,151 | 1.64 |
| DUNWOD | VL | 165 | 1,536 | $727 | 0.47 |
| DUNWOD | VS | 279 | 1,687 | $3,813 | 2.26 |
| GENESE | VL | 307 | 2,706 | $-1,971 | -0.73 |
| GENESE | VS | 220 | 1,336 | $1,777 | 1.33 |
| HUD VL | VL | 209 | 1,941 | $-933 | -0.48 |
| HUD VL | VS | 240 | 1,516 | $4,409 | 2.91 |
| LONGIL | VL | 95 | 898 | $1,052 | 1.17 |
| LONGIL | VS | 265 | 1,252 | $3,023 | 2.42 |
| MHK VL | VL | 386 | 3,200 | $-8,385 | -2.62 |
| MHK VL | VS | 187 | 1,180 | $2,283 | 1.94 |
| MILLWD | VL | 183 | 1,686 | $-23 | -0.01 |
| MILLWD | VS | 272 | 1,676 | $4,510 | 2.69 |
| N.Y.C. | VL | 159 | 1,487 | $-224 | -0.15 |
| N.Y.C. | VS | 273 | 1,729 | $3,371 | 1.95 |
| NORTH | VL | 298 | 2,309 | $-3,306 | -1.43 |
| NORTH | VS | 196 | 1,096 | $1,591 | 1.45 |
| WEST | VL | 232 | 2,013 | $-208 | -0.10 |
| WEST | VS | 263 | 1,508 | $1,219 | 0.81 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 5,834 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 61% |
| Within $5 of the DA | 92% |
| Median distance in the money | $1.52/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 12.2% |
| Same, maximum zone-hour | 1000% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-31 | 2026-12-30 11:20:28 | 5.4 | ok | outside-cron | results 2026-12-31; settled 2026-12-29 |
| bids | 2026-12-31 | 2026-12-30 03:20:29 | 42.7 | ok | outside-cron | 1551 steps, 5,138 MW supply and 7,198 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-30 | 2026-12-29 12:40:31 | 3.4 | ok | outside-cron | nothing to do |
| results | 2026-12-30 | 2026-12-29 11:20:42 | 4.6 | ok | outside-cron | results 2026-12-30; settled 2026-12-28 |
| bids | 2026-12-30 | 2026-12-29 03:20:25 | 29.1 | ok | outside-cron | 1551 steps, 5,957 MW supply and 7,178 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-29 | 2026-12-28 12:40:30 | 2.4 | ok | outside-cron | nothing to do |
| results | 2026-12-29 | 2026-12-28 11:20:26 | 4.0 | ok | outside-cron | results 2026-12-29; settled 2026-12-27 |
| bids | 2026-12-29 | 2026-12-28 03:20:25 | 28.8 | ok | outside-cron | 1584 steps, 5,532 MW supply and 7,424 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-28 | 2026-12-27 12:40:25 | 1.7 | ok | outside-cron | nothing to do |
| results | 2026-12-28 | 2026-12-27 11:20:26 | 5.1 | ok | outside-cron | results 2026-12-28; settled 2026-12-26 |
| bids | 2026-12-28 | 2026-12-27 03:20:28 | 36.0 | ok | outside-cron | 1584 steps, 4,968 MW supply and 7,355 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-27 | 2026-12-26 12:40:28 | 2.2 | ok | outside-cron | nothing to do |
| results | 2026-12-27 | 2026-12-26 11:20:26 | 4.0 | ok | outside-cron | results 2026-12-27; settled 2026-12-25 |
| bids | 2026-12-27 | 2026-12-26 03:20:27 | 33.1 | ok | outside-cron | 1584 steps, 5,120 MW supply and 7,229 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-26 | 2026-12-25 12:40:26 | 3.0 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
