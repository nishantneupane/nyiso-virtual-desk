# Research note A: The NYISO day-ahead premium, 2021 to 2026

*A median story, not a mean story.* Written 2026-11-30 from 570,218 zone-hours of public NYISO data, January 2021 to 30 November 2026. Reproduce with `uv run desk research dart`.

## The claim

In every New York zone, in every year, the day-ahead price beat the real-time price in the typical hour: the median spread is positive, between $1 and $7/MWh, and day-ahead wins 54% to 68% of hours. Yet a trader who sold day-ahead in New York City every hour since 2021 lost about $32,000 per MW. The premium lives in the median hour and dies in the top 1% of hours, which carry swings of $150 to $2,900/MWh and flip the annual mean negative in the downstate zones roughly every other year. The spread is a risk premium paid for carrying the tail, and the tail is seasonal, intraday and, as January 2026 showed, two-sided.

## 1. The premium is there in the median, everywhere

![Mean and median DART by zone and year](figures/A1-dart-by-zone-year.png)

Averaged across the eleven zones:

| Year | Mean DA − RT | Median DA − RT | Share of hours DA > RT | Mean RT price |
|---|---|---|---|---|
| 2021 | +0.04 | +1.10 | 56% | 37.0 |
| 2022 | −1.95 | +3.62 | 60% | 74.7 |
| 2023 | +0.86 | +1.54 | 60% | 30.3 |
| 2024 | +0.77 | +1.33 | 60% | 35.9 |
| 2025 | +0.06 | +2.13 | 59% | 60.7 |
| 2026 to Nov | +3.66 | +1.97 | 59% | 61.1 |

The median premium scales with the price level and its volatility: it was largest in 2022, the gas-shock year, when the mean was most negative. That is the signature of a risk premium, not of a forecasting bias. Upstate zones show a smaller median (about $1.2) with a smaller standard deviation ($40); downstate zones a larger median ($2.2) with a larger standard deviation ($54) and a mean of zero.

## 2. The top 1% of hours decide the year

For New York City, removing the 88 hours per year with the largest absolute spread:

| Year | Mean, all hours | Mean, excluding top 1% | Contribution of the top 1% | DA > RT share, excluding top 1% |
|---|---|---|---|---|
| 2021 | +0.06 | +1.25 | −1.18 | 58% |
| 2022 | −2.69 | +2.21 | −4.88 | 64% |
| 2023 | +0.53 | +2.00 | −1.45 | 63% |
| 2024 | 0.00 | +1.32 | −1.30 | 60% |
| 2025 | −1.62 | +1.64 | −3.25 | 59% |
| 2026 | +3.29 | +2.04 | +1.27 | 60% |

Ninety-nine percent of hours deliver a steady $1.3 to $2.2/MWh to the day-ahead seller. The remaining 1% took back between $1.2 and $4.9/MWh per hour of the whole year in 2021 to 2025, enough to flip the sign in two of five years in New York City and in three of five on Long Island and in Millwood. Upstate the tail is smaller and never flipped the sign in WEST.

![Cumulative P&L of selling 1 MW day-ahead every hour](figures/A4-naive-cumulative-pnl.png)

The cumulative view, after a $0.50/MWh charge: New York City −$32k and Long Island −$42k per MW over six years. WEST and CAPITL end positive, but almost entirely because of one week in January 2026 (Section 5). Before that week, WEST had earned about $10k per MW in five years and CAPITL roughly nothing. Unconditional day-ahead selling is not a strategy anywhere in New York.

## 3. Where in the day and the year it lives

![Hour-of-day by season, New York City](figures/A2-hour-season.png)

New York City, all years:

| Season | Mean | Median | DA > RT | 1st percentile |
|---|---|---|---|---|
| Winter | +2.2 | +3.5 | 60% | −155 |
| Spring | −0.3 | +1.7 | 60% | −72 |
| Summer | −2.5 | +1.2 | 60% | −160 |
| Autumn | +0.3 | +2.0 | 60% | −69 |

Winter is the only season where the mean and the median agree: day-ahead carries a positive premium through the morning (06:00 to 09:00, $3.7 to $6.1) and the evening (15:00 to 18:00, $4.3 to $6.0). Summer afternoons are the opposite: at 17:00 the day-ahead seller wins 70% of hours and loses $21.5/MWh on average, the single most asymmetric cell in the dataset. The hit rate is highest exactly where the losses are largest, which is what makes the premium a trap for anyone who sizes on win rate.

Peak hours (07:00 to 22:00) have a median spread of +$3.0 and a mean of −$0.3; off-peak hours a median of +$0.7 and a mean of +$0.3. The money and the risk are both in the peak block.

## 4. Month by month

![Monthly hit rate versus monthly mean, New York City](figures/A3-monthly-hitrate-vs-mean.png)

Day-ahead won more than half the hours in 68 of 71 months, and still lost 38 of them. The worst months were December 2022 (Winter Storm Elliott, −$19/MWh), June and July 2025 (heat, −$17), and January 2025. The best month by far was January 2026 (+$40), for the reason in the next section.

The twelve largest daily spreads in New York City:

| Day | Mean DA | Mean RT | DA − RT | RT max |
|---|---|---|---|---|
| 2022-12-24 | 232 | 877 | −645 | 3,121 |
| 2026-01-28 | 834 | 255 | +579 | 394 |
| 2026-01-27 | 658 | 341 | +317 | 560 |
| 2025-06-24 | 141 | 440 | −299 | 2,134 |
| 2022-12-23 | 117 | 416 | −299 | 2,673 |
| 2026-01-29 | 529 | 235 | +294 | 317 |
| 2026-01-24 | 251 | 515 | −264 | 2,053 |
| 2025-07-01 | 69 | 323 | −254 | 2,535 |
| 2026-07-01 | 124 | 321 | −196 | 1,693 |
| 2026-01-26 | 491 | 320 | +171 | 468 |
| 2022-03-29 | 113 | 256 | −143 | 740 |
| 2022-08-09 | 129 | 269 | −140 | 934 |

Seven of the twelve are real-time spikes that punished the day-ahead seller. The other five are something rarer, and all from one week.

## 5. Case: January 2026, the two-sided tail

| Day | NYC mean DA | NYC mean RT | DA − RT | RT max | Pre-close forecast miss (MW) | NYC temp (°C) |
|---|---|---|---|---|---|---|
| 01-23 | 126 | 126 | 0 | 377 | −289 | −1.5 |
| 01-24 | 251 | 515 | −264 | 2,053 | −874 | −10.2 |
| 01-25 | 385 | 421 | −36 | 795 | −1,474 | −9.8 |
| 01-26 | 491 | 320 | +171 | 468 | −541 | −6.3 |
| 01-27 | 658 | 341 | +317 | 560 | −614 | −10.0 |
| 01-28 | 834 | 255 | +579 | 394 | −382 | −10.3 |
| 01-29 | 529 | 235 | +294 | 317 | −660 | −11.4 |
| 01-30 | 389 | 257 | +132 | 495 | −825 | −12.4 |

On 24 January the cold arrived, the pre-close load forecast under-shot by 874 MW, and real time spiked to $2,053. Then, for the next five days, the day-ahead market priced the fear: $490 to $834/MWh against real-time outturns of $235 to $341, with the forecast still under-shooting load by 400 to 800 MW and temperatures at −10 °C. Every zone except Long Island cleared about $600 day-ahead against $280 real-time over 26 to 29 January, a $340/MWh gift to anyone short day-ahead. Those six days contribute +$3.0 of the +$3.7 all-zone mean for 2026 to date; without them 2026 looks like 2024.

The tail, in other words, is not only a real-time spike. The day-ahead overshoot after a spike is as large, lasts longer, and is the mirror-image trade.

## 6. Case: the week of 16 to 20 November 2026

| Day, 07:00 ET | NYC DA | NYC RT | Forecast miss (MW) |
|---|---|---|---|
| 11-16 | 79 | 165 | −401 |
| 11-17 | 66 | 65 | −652 |
| 11-18 | 67 | 130 | −909 |
| 11-19 | 70 | 60 | −1,029 |
| 11-20 | 66 | 149 | −877 |

Five mornings running, the load forecast available before the 05:00 close under-shot the 07:00 ramp by 400 to 1,030 MW at mild temperatures of 3 to 8 °C. On 20 November the 08:00 hour cleared $42 day-ahead and $325 real-time. The real-time price was $307 of energy and zero congestion in every zone from WEST to Long Island; wind fell 320 MW into the ramp and "other fossil" generation that had been zero at 07:00 ran 185 MW at 08:00. That is a system-wide ramp shortfall on an under-forecast morning, not a New York City event, and it is the kind of hour a model of the forecast miss should be able to flag.

## 7. What this means for the desk

1. **Do not sell the premium unconditionally.** The 60% hit rate is real and it is not enough. Position sizing must assume that 1% of hours carry swings of $150 to $2,900 per MWh.
2. **The shapes to test are seasonal and intraday.** Virtual supply in winter mornings and evenings; virtual load in summer afternoons from 13:00 to 19:00, where day-ahead has been losing an average of $4 to $21/MWh at a 60% to 70% hit rate.
3. **The after-spike overshoot is a testable rule.** Following a real-time spike day, day-ahead overshot real time for five days in January 2026 and cleared $340 above it. How general that is across 2021 to 2025 spikes is the next question.
4. **The pre-close load forecast under-shoots, and the miss has a sign.** It under-forecast by 373 MW on average in November and by 400 to 1,500 MW on the January cold days. Hours with a 500 MW under-forecast ran $4 above day-ahead in November. A weather-driven model of the miss is the first forecasting target.
5. **Downstate is where the money and the risk are.** Larger median premium, larger tail, mean of zero over six years. Upstate zones pay less and punish less.

## Method and caveats

Hourly day-ahead LBMP against hourly-integrated real-time LBMP at the eleven load zones, both from NYISO's public files; no virtual-transaction charges except the $0.50/MWh haircut in the cumulative chart. The pre-close forecast is the latest NYISO load forecast vintage published before 05:00 ET on the day before. One market, six years, one of them partial. Long Island's exclusion from the January 2026 overshoot is unexplained and worth its own look. Nothing here is a backtest; it is the map the backtest will be drawn on.
