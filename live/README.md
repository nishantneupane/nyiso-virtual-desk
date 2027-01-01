# Live desk

_Rebuilt 2027-01-01 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 27 |
| Settled days | 25 |
| Consecutive clean days | 27 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2027-01-02: ok at 2027-01-01 11:20:27 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 25 | held-out 2024 to November 2026 |
| Net P&L | $10,921 |  |
| Net at the ladder's $0.50 charge | $-4,927 |  |
| Gross P&L | $16,682 |  |
| Cleared MWh | 43,217 |  |
| Cleared MWh per day | 1,729 | 1,485 |
| Net P&L per cleared MWh | 0.25 | 0.88 |
| Hit rate, cleared steps | 61% |  |
| Hit rate, active days | 56% | 56% |
| Sharpe (annualised, sqrt 365) | 1.10 | 1.50 |
| Max drawdown | $30,007 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -598% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2027-01-02 | ok | yes | 2026-12 | 1584 | 11,172 | 254 |  |  |  |  |  |  |  |
| 2027-01-01 | ok | yes | 2026-12 | 1584 | 13,840 | 298 |  |  |  |  |  |  |  |
| 2026-12-31 | ok | yes | 2026-12 | 1551 | 12,336 | 186 | 1,203 | $-2,059 | $160 | $-2,219 | $-2,660 | 59% | 96% |
| 2026-12-30 | ok | yes | 2026-12 | 1551 | 13,135 | 401 | 3,348 | $3,003 | $446 | $2,557 | $1,329 | 61% | 90% |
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
| CAPITL | VL | 325 | 2,916 | $-1,690 | -0.58 |
| CAPITL | VS | 200 | 1,309 | $3,080 | 2.35 |
| CENTRL | VL | 400 | 3,347 | $-5,757 | -1.72 |
| CENTRL | VS | 219 | 1,372 | $1,779 | 1.30 |
| DUNWOD | VL | 205 | 1,860 | $987 | 0.53 |
| DUNWOD | VS | 291 | 1,758 | $3,462 | 1.97 |
| GENESE | VL | 352 | 3,095 | $-1,852 | -0.60 |
| GENESE | VS | 229 | 1,390 | $1,491 | 1.07 |
| HUD VL | VL | 254 | 2,294 | $-677 | -0.30 |
| HUD VL | VS | 248 | 1,571 | $3,998 | 2.55 |
| LONGIL | VL | 118 | 1,075 | $1,008 | 0.94 |
| LONGIL | VS | 273 | 1,278 | $3,109 | 2.43 |
| MHK VL | VL | 447 | 3,670 | $-8,195 | -2.23 |
| MHK VL | VS | 188 | 1,184 | $2,272 | 1.92 |
| MILLWD | VL | 227 | 2,038 | $300 | 0.15 |
| MILLWD | VS | 278 | 1,715 | $4,278 | 2.49 |
| N.Y.C. | VL | 192 | 1,768 | $582 | 0.33 |
| N.Y.C. | VS | 292 | 1,825 | $3,000 | 1.64 |
| NORTH | VL | 355 | 2,751 | $-2,850 | -1.04 |
| NORTH | VS | 203 | 1,144 | $1,390 | 1.21 |
| WEST | VL | 264 | 2,278 | $40 | 0.02 |
| WEST | VS | 274 | 1,577 | $1,168 | 0.74 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 6,386 |
| Within $1 of the DA | 36% |
| Within $2 of the DA | 60% |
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
| results | 2027-01-02 | 2027-01-01 11:20:23 | 3.7 | ok | outside-cron | results 2027-01-02; settled 2026-12-31 |
| bids | 2027-01-02 | 2027-01-01 03:20:21 | 17.5 | ok | outside-cron | 1584 steps, 4,605 MW supply and 6,567 MW load summed over hours; model 2026-12 (stale, refit due); feeds ok 9/9 |
| results | 2027-01-01 | 2026-12-31 12:40:27 | 2.2 | ok | outside-cron | nothing to do |
| results | 2027-01-01 | 2026-12-31 11:20:23 | 4.6 | ok | outside-cron | results 2027-01-01; settled 2026-12-30 |
| bids | 2027-01-01 | 2026-12-31 03:20:26 | 30.9 | ok | outside-cron | 1584 steps, 6,408 MW supply and 7,432 MW load summed over hours; model 2026-12 (stale, refit due); feeds ok 9/9 |
| results | 2026-12-31 | 2026-12-30 12:40:32 | 2.3 | ok | outside-cron | nothing to do |
| results | 2026-12-31 | 2026-12-30 11:20:28 | 5.4 | ok | outside-cron | results 2026-12-31; settled 2026-12-29 |
| bids | 2026-12-31 | 2026-12-30 03:20:29 | 42.7 | ok | outside-cron | 1551 steps, 5,138 MW supply and 7,198 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-30 | 2026-12-29 12:40:31 | 3.4 | ok | outside-cron | nothing to do |
| results | 2026-12-30 | 2026-12-29 11:20:42 | 4.6 | ok | outside-cron | results 2026-12-30; settled 2026-12-28 |
| bids | 2026-12-30 | 2026-12-29 03:20:25 | 29.1 | ok | outside-cron | 1551 steps, 5,957 MW supply and 7,178 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-29 | 2026-12-28 12:40:30 | 2.4 | ok | outside-cron | nothing to do |
| results | 2026-12-29 | 2026-12-28 11:20:26 | 4.0 | ok | outside-cron | results 2026-12-29; settled 2026-12-27 |
| bids | 2026-12-29 | 2026-12-28 03:20:25 | 28.8 | ok | outside-cron | 1584 steps, 5,532 MW supply and 7,424 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-28 | 2026-12-27 12:40:25 | 1.7 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
