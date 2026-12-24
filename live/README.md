# Live desk

_Rebuilt 2026-12-24 12:40 ET from the files in this folder by `desk live dashboard`. Bids come from the frozen ladder in `desk.yaml` on the month's committed model; the jobs are GitHub Actions workflows and nothing here is edited by hand._

## Status

|  |  |
|---|---|
| First operating day | 2026-12-07 |
| Operating days with a sheet | 19 |
| Settled days | 17 |
| Consecutive clean days | 19 of 5 (scheduled run, sheet finished before the 05:00 ET close) |
| Model in use | models/2026-12 |
| Last run | results for 2026-12-25: ok at 2026-12-24 11:20:31 ET |
| Settlement charge | $0.1333/MWh on cleared MWh (NYISO Rate Schedule 1, virtual transactions) |

## Track record, settled days

|  | live | backtest, held-out 2024 to November 2026 |
|---|---|---|
| Days settled | 17 | held-out 2024 to November 2026 |
| Net P&L | $22,804 |  |
| Net at the ladder's $0.50 charge | $12,327 |  |
| Gross P&L | $26,612 |  |
| Cleared MWh | 28,571 |  |
| Cleared MWh per day | 1,681 | 1,485 |
| Net P&L per cleared MWh | 0.80 | 0.88 |
| Hit rate, cleared steps | 62% |  |
| Hit rate, active days | 59% | 56% |
| Sharpe (annualised, sqrt 365) | 2.98 | 1.50 |
| Max drawdown | $23,379 | $225,543 |
| Worst day | $-20,235 (2026-12-09) |  |
| Tail events' share of P&L | -168% |  |

![L1-cumulative-pnl](figures/L1-cumulative-pnl.png)

![L2-daily-pnl](figures/L2-daily-pnl.png)

## Day by day

| day | status | before close | model | steps | MW offered | cleared | MWh | gross | charges | net | net at $0.50 | hit rate | RT inside 90% band |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-25 | ok | yes | 2026-12 | 1584 | 13,805 | 162 |  |  |  |  |  |  |  |
| 2026-12-24 | ok | yes | 2026-12 | 1584 | 12,784 | 196 |  |  |  |  |  |  |  |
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
| CAPITL | VL | 198 | 1,802 | $-1,338 | -0.74 |
| CAPITL | VS | 162 | 1,034 | $3,549 | 3.43 |
| CENTRL | VL | 223 | 1,914 | $-1,989 | -1.04 |
| CENTRL | VS | 148 | 889 | $1,644 | 1.85 |
| DUNWOD | VL | 140 | 1,302 | $757 | 0.58 |
| DUNWOD | VS | 207 | 1,255 | $2,983 | 2.38 |
| GENESE | VL | 208 | 1,852 | $2,099 | 1.13 |
| GENESE | VS | 166 | 998 | $1,301 | 1.30 |
| HUD VL | VL | 175 | 1,620 | $-239 | -0.15 |
| HUD VL | VS | 183 | 1,180 | $4,019 | 3.41 |
| LONGIL | VL | 74 | 697 | $1,342 | 1.92 |
| LONGIL | VS | 196 | 905 | $2,639 | 2.92 |
| MHK VL | VL | 255 | 2,183 | $-3,525 | -1.62 |
| MHK VL | VS | 135 | 825 | $1,697 | 2.06 |
| MILLWD | VL | 149 | 1,373 | $283 | 0.21 |
| MILLWD | VS | 206 | 1,264 | $3,714 | 2.94 |
| N.Y.C. | VL | 129 | 1,202 | $158 | 0.13 |
| N.Y.C. | VS | 209 | 1,314 | $2,767 | 2.11 |
| NORTH | VL | 226 | 1,815 | $-1,061 | -0.58 |
| NORTH | VS | 116 | 616 | $556 | 0.90 |
| WEST | VL | 173 | 1,508 | $992 | 0.66 |
| WEST | VS | 176 | 1,024 | $456 | 0.45 |

![L3-by-zone-side](figures/L3-by-zone-side.png)

## Clearing: how far in the money, how much of the market

|  |  |
|---|---|
| Cleared steps | 4,212 |
| Within $1 of the DA | 38% |
| Within $2 of the DA | 62% |
| Within $5 of the DA | 92% |
| Median distance in the money | $1.47/MWh |
| Our cleared MW as a share of the market's scheduled virtual MW on our side, median | 11.8% |
| Same, maximum zone-hour | 1000% |

_Week 8 found that steps within $5 of the DA were 62% of the cleared steps and 13% of the P&L, and that a $1 price impact would take three quarters of the P&L. The desk is a price taker on paper; these two lines are what it would have to defend with real MW._

## The latest settled day

![L4-latest-day](figures/L4-latest-day.png)

## Runs

| job | operating day | started (ET) | seconds | status | trigger | detail |
|---|---|---|---|---|---|---|
| results | 2026-12-25 | 2026-12-24 11:20:27 | 3.8 | ok | outside-cron | results 2026-12-25; settled 2026-12-23 |
| bids | 2026-12-25 | 2026-12-24 03:20:31 | 77.4 | ok | outside-cron | 1584 steps, 6,401 MW supply and 7,404 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-24 | 2026-12-23 12:40:30 | 3.3 | ok | outside-cron | nothing to do |
| results | 2026-12-24 | 2026-12-23 11:20:29 | 3.8 | ok | outside-cron | results 2026-12-24; settled 2026-12-22 |
| bids | 2026-12-24 | 2026-12-23 03:20:43 | 53.6 | ok | outside-cron | 1584 steps, 5,198 MW supply and 7,586 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-23 | 2026-12-22 12:40:27 | 2.3 | ok | outside-cron | nothing to do |
| results | 2026-12-23 | 2026-12-22 11:20:33 | 5.9 | ok | outside-cron | results 2026-12-23; settled 2026-12-21 |
| bids | 2026-12-23 | 2026-12-22 03:20:27 | 75.6 | ok | outside-cron | 1584 steps, 6,632 MW supply and 7,832 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-22 | 2026-12-21 12:40:26 | 1.3 | ok | outside-cron | nothing to do |
| results | 2026-12-22 | 2026-12-21 11:20:31 | 7.1 | ok | outside-cron | results 2026-12-22; settled 2026-12-20 |
| bids | 2026-12-22 | 2026-12-21 03:20:31 | 79.2 | ok | outside-cron | 1584 steps, 6,051 MW supply and 6,860 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-21 | 2026-12-20 12:40:29 | 3.1 | ok | outside-cron | nothing to do |
| results | 2026-12-21 | 2026-12-20 11:20:32 | 5.1 | ok | outside-cron | results 2026-12-21; settled 2026-12-19 |
| bids | 2026-12-21 | 2026-12-20 03:20:38 | 30.9 | ok | outside-cron | 1584 steps, 6,537 MW supply and 7,801 MW load summed over hours; model 2026-12; feeds ok 9/9 |
| results | 2026-12-20 | 2026-12-19 12:40:31 | 2.7 | ok | outside-cron | nothing to do |

## Files

`bids/YYYY-MM-DD.csv` the sheet (zone, hour, side, level, price, mw); `forecasts/` the quantiles behind it, with the DA and RT added when they post; `results/` the sheet against the DA; `settled/` the P&L on the hourly RT; `feeds/` what each feed had delivered when the sheet was built; `runs.csv` every job run; `track-record.csv` this page's daily table.
