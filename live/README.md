# Live desk

_Rebuilt 2026-12-29 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 24 |
| Settled days | 22 |
| Consecutive clean days | 24 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-30: ok at 2026-12-29 11:20:47 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 22 | held-out 2024 to November 2026 |
| Net P&L | $7,228 |  |
| Net at the ladder's $0.50 charge | $-6,323 |  |
| Gross P&L | $12,154 |  |
| Cleared MWh | 36,956 |  |
| Cleared MWh per day | 1,680 | 1,485 |
| Net P&L per cleared MWh | 0.20 | 0.88 |
| Hit rate, cleared steps | 60% |  |
| Hit rate, active days | 55% | 56% |
| Sharpe (annualised, sqrt 365) | 0.78 | 1.50 |
| Max drawdown | $30,007 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -829% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-30 | ok | yes | 2026-12 | 1551 | 13,135 | 401 |  |  |  |  |  |  |  |
| 2026-12-29 | ok | yes | 2026-12 | 1584 | 12,956 | 220 |  |  |  |  |  |  |  |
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
| CAPITL | VL | 254 | 2,298 | $-2,126 | -0.93 |
| CAPITL | VS | 190 | 1,231 | $3,678 | 2.99 |
| CENTRL | VL | 323 | 2,704 | $-6,199 | -2.29 |
| CENTRL | VS | 204 | 1,287 | $2,075 | 1.61 |
| DUNWOD | VL | 157 | 1,458 | $501 | 0.34 |
| DUNWOD | VS | 267 | 1,617 | $3,558 | 2.20 |
| GENESE | VL | 289 | 2,536 | $-2,199 | -0.87 |
| GENESE | VS | 220 | 1,336 | $1,777 | 1.33 |
| HUD VL | VL | 204 | 1,891 | $-1,103 | -0.58 |
| HUD VL | VS | 232 | 1,482 | $4,236 | 2.86 |
| LONGIL | VL | 91 | 858 | $949 | 1.11 |
| LONGIL | VS | 253 | 1,215 | $2,681 | 2.21 |
| MHK VL | VL | 363 | 3,000 | $-8,567 | -2.86 |
| MHK VL | VS | 185 | 1,170 | $2,236 | 1.91 |
| MILLWD | VL | 174 | 1,598 | $-272 | -0.17 |
| MILLWD | VS | 263 | 1,626 | $4,300 | 2.64 |
| N.Y.C. | VL | 150 | 1,398 | $-419 | -0.30 |
| N.Y.C. | VS | 270 | 1,714 | $3,326 | 1.94 |
| NORTH | VL | 278 | 2,173 | $-3,484 | -1.60 |
| NORTH | VS | 191 | 1,064 | $1,527 | 1.43 |
| WEST | VL | 208 | 1,798 | $-431 | -0.24 |
| WEST | VS | 261 | 1,500 | $1,186 | 0.79 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 5,648 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 60% |
| Within $5 of the DA | 92% |
| Median distance in the money | $1.55/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 12.2% |
| Same, maximum zone-hour | 1000% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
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
| results | 2026-12-26 | 2026-12-25 11:20:40 | 5.6 | ok | outside-cron | results 2026-12-26; settled 2026-12-24 |
| bids | 2026-12-26 | 2026-12-25 03:20:41 | 74.1 | ok | outside-cron | 1573 steps, 3,417 MW supply and 7,060 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-25 | 2026-12-24 12:40:34 | 2.9 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
