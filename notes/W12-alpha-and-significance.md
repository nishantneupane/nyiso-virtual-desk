# Week 12: Significance and alpha

*The frozen ladder's five-year daily P&L put to two questions a Sharpe ratio does not answer on its own: whether the mean is distinguishable from luck once the fat tails are respected, and whether the return is more than the day-ahead premium it sells, measured against selling that premium with no forecast at all.* Written 2026-12-15. Reproduce with `uv run desk sim alpha`.

## The claim

On the held-out window, January 2024 to November 2026, the frozen ladder's mean daily P&L is positive at a one-sided p of 0.003 by a bootstrap over days and 0.016 by a bootstrap over whole months, against 0.005 from the textbook t-test that the tails make unreliable. Take out January 2026, which made 57% of the window's money, and all three tests sit between 0.04 and 0.05. Against a benchmark that sells 1 MW of virtual supply in every zone and every hour with no forecast, the ladder carries 29% of the premium exposure a blind seller of its own volume would carry and earns $903 a day, about $330 thousand a year, that the exposure does not explain, with a t-statistic of 2.5 and a p of 0.009; without January 2026 it is $617 a day at p 0.03. The blind seller at the desk's volume made about the same money over the window with four times the drawdown. The live record, eight settled days on 15 December, has a Sharpe of 3.9 and a t-statistic of 0.6, which is to say nothing yet. This note is a check on a result already seen, not a pre-registered test, and what it says is that the forecast picks its hours better than selling blind, on paper, before price impact.

## 1. What was tested and how

**The series.** The daily net P&L of the frozen ladder in `desk.yaml` (virtual supply at the 60, 75 and 90% quantiles plus the charge, virtual load at the 40, 25 and 10% quantiles minus it, $100 of CVaR per step, 10 MW cap, $0.50 charge) over the 1,795 days from 1 January 2022 to 30 November 2026, built from the Week 6 walk-forward quantiles exactly as Week 8 scored it, with zero on days nothing cleared. Nothing is refit.

**Three windows.** The full window; the held-out window from 1 January 2024, since the ladder was chosen on 2022 and 2023 (W8, section 6); and the held-out window without its best month, which the data names as January 2026. The third window is not a fair test of anything, since no strategy survives having its best month removed by hand; it is there to show how much of the answer one month carries.

**Significance.** The question is one-sided: is the mean daily P&L above zero. Three answers. The textbook t-test, with its p from the normal distribution. A bootstrap over days: the window's days are resampled with replacement 10,000 times and p is the share of resampled means at or below zero. A block bootstrap over months: the window's calendar months are resampled with replacement, each month's run of days kept together, because good and bad days cluster, and a cold week is one event rather than seven. The t-test is reported because it is what people quote; the daily P&L has a skew of 7 and a kurtosis of 134 on the held-out window, so the mean of 1,065 such days is not normal in any useful sense, and the month bootstrap is the number to carry.

**The benchmark.** One megawatt of virtual supply offered in every zone and every hour, 11 zones by 24 hours, 264 MWh a day, always clearing (an offer at any price below the day-ahead clears, so sell at zero), settled on the hourly real-time price and charged $0.50 per MWh like the ladder. It is the premium with no forecast: note A found the day-ahead price above the real-time price in the median hour in every zone and every year, and selling it everywhere is the trade a desk would make with that fact and nothing else.

**The regression.** Desk P&L on benchmark P&L, day by day within each window: P&L = alpha + beta × benchmark. Beta is dollars of desk P&L per dollar of benchmark P&L. A blind seller at the desk's own volume, 1,485 MWh a day on the held-out window, is 5.63 copies of the benchmark, so beta divided by 5.63 is the share of a blind seller's premium exposure the ladder keeps. The standard error and p-value of alpha come from a pair bootstrap: days are resampled with replacement, the regression refit, 10,000 times, and p is the share of refits with an intercept at or below zero.

**What is post hoc.** The benchmark, the windows and the tests were chosen after the Week 7 and Week 8 results were known, the ex-January window most of all. The ladder itself was chosen on the development window by a rule written in advance, so the held-out numbers are out of sample with respect to the ladder and in sample with respect to the decision to run this test. That is said here once.

## 2. Is the mean distinguishable from luck?

| window | days | net P&L | Sharpe | t | p, t-test | p, days | p, months | days positive | skew | kurtosis |
|---|---|---|---|---|---|---|---|---|---|---|
| 2022 to November 2026 | 1,795 | $2,222,008 | 1.59 | 3.52 | 0.0002 | under 0.0001 | 0.0005 | 57% | 5.8 | 122 |
| held-out, 2024 to November 2026 | 1,065 | $1,384,486 | 1.50 | 2.57 | 0.005 | 0.003 | 0.016 | 56% | 7.4 | 134 |
| held-out without January 2026 | 1,034 | $598,810 | 1.02 | 1.72 | 0.043 | 0.045 | 0.048 | 56% | −2.7 | 40 |

`figures/W12-significance.csv`.

**Over the whole window the answer is yes by every test**, and the full window is the one the ladder's development years sit inside, so it is the weaker claim. **On the held-out window the answer is still yes.** If the ladder's true mean were zero, a run of 1,065 days this good would come up about three times in a thousand by the day bootstrap and about sixteen times in a thousand by the month bootstrap. The gap between those two is the clustering: the month bootstrap knows that January 2026 was one event, and it is the number to quote. **Without January 2026 the answer is at the edge.** The Sharpe falls from 1.5 to 1.0 and all three p-values land between 0.04 and 0.05: positive, and one bad month from not being so.

**The shape of the P&L is why the textbook number cannot be trusted.** Fifty-six percent of held-out days are positive, 594 of 1,065, which a coin would do with probability under one in ten thousand; that is the premium being collected in small amounts most days. The mean is made elsewhere. January 2026 earned $786 thousand of the held-out $1,384 thousand, 57%, and the December-to-February months together earned 66%. A series in which one month is the majority of five years' profit has a standard error the t-test cannot see, and the month bootstrap, which can, roughly triples the p-value.

## 3. Is it more than the premium?

![The ladder against selling the premium blind](figures/W12-1-benchmark.png)

The held-out window, cumulative net P&L: the ladder; the benchmark at 1 MW; and the benchmark scaled to the desk's own volume, 5.63 MW in every zone-hour, which is what a desk of this size would have done with the premium and no forecast.

| window | benchmark, 1 MW | benchmark Sharpe | correlation | beta | beta of a blind seller at the desk's volume | exposure kept | alpha per day | alpha per year | t | p |
|---|---|---|---|---|---|---|---|---|---|---|
| 2022 to November 2026 | $61,216 | 0.09 | 0.55 | 1.13 | 5.68 | 20% | $1,199 | $437,783 | 4.0 | under 0.0001 |
| held-out, 2024 to November 2026 | $263,226 | 0.65 | 0.70 | 1.61 | 5.63 | 29% | $903 | $329,549 | 2.5 | 0.009 |
| held-out without January 2026 | −$48,148 | −0.22 | 0.30 | 0.81 | 5.70 | 14% | $617 | $225,070 | 1.9 | 0.031 |

`figures/W12-alpha.csv`; the monthly series behind the figure in `figures/W12-monthly.csv`.

**Selling the premium blind is a worse business than it looks in note A.** Over the five years 1 MW everywhere earned $61 thousand at a Sharpe of 0.09: 2022 took back in January and in Elliott's week what the ordinary hours paid. On the held-out window it earned $263 thousand at a Sharpe of 0.65, and at the desk's volume that is $1.48 million against the ladder's $1.38 million, so a blind seller of the same size made slightly more money. The price was a drawdown of $961 thousand from 28 January to 1 July 2025, with June 2025 alone losing $653 thousand, and a worst day of −$391 thousand; the ladder's drawdown on the same window was $226 thousand and its worst day −$152 thousand. The same money at a quarter of the drawdown is what a beta of 1.6 against a blind 5.6 means in dollars.

**The ladder is mostly the premium trade in direction, and something else in size.** The correlation of 0.70 says the two series rise and fall together: when selling day-ahead pays, the ladder pays. The regression says that after that co-movement is paid for, $903 a day is left, $330 thousand a year, with a bootstrap standard error of $365 a day, a t-statistic of 2.5 and a p of 0.009. Month by month the ladder beat the scaled benchmark in 22 of the 35 held-out months and was positive in 20 against the benchmark's 16. The ladder's best held-out months after January 2026 were May 2025, September 2026, September 2025 and January 2024, between $103 thousand and $124 thousand each, in months when the 1 MW benchmark made between −$3 thousand and $65 thousand; its worst were November 2026, August 2025 and April 2024, between −$85 thousand and −$91 thousand.

![Monthly P&L, the ladder against the benchmark](figures/W12-2-alpha.png)

**January 2026 is the whole of the blind seller's profit and about half of the ladder's.** The benchmark made $311 thousand per MW in that month, more than its entire held-out total, so without it the blind seller lost $48 thousand per MW while the ladder made $599 thousand. On that window the ladder's beta falls to 0.81, one seventh of a blind seller's, and its alpha to $617 a day at a t of 1.9 and p of 0.03. The forecast's contribution, in other words, is clearer in the months the premium did not pay than in the month it paid everyone.

## 4. What the live record can say

Eight settled days on 15 December 2026, from `live/track-record.csv`: $18,992 net, a mean of $2,374 a day with a standard deviation of $11,580, an annualised Sharpe of 3.9 and a t-statistic of 0.58, one-sided p of 0.28. The Sharpe is what eight days of anything produce and the dashboard withholds it until ten. At the held-out Sharpe of 1.5, which is 0.079 a day, the t-statistic of the live mean reaches 2 after about 640 days; the alpha's t of 2.5 on 1,065 days would reach 2 on about 700 days of the same quality. The live record will say something about calibration within weeks, since every zone-hour tests the forecast's band, and something about the mean in about two years. Until then its job is to show that the bids were placed before the prices existed and that the process holds.

## 5. What this note does not claim

**It is not a pre-registered test.** The benchmark and the windows were chosen with the Week 8 results in view. A reader who wants a clean number should take the month bootstrap on the held-out window, p 0.016, and the alpha's p of 0.009, and discount both for the fact that the test was designed by someone who had seen the answer.

**One factor is not a factor model.** The benchmark is the premium sold flat. A ladder that is long winter volatility and short summer volatility could show alpha against it and none against a two-factor version that prices the tail separately; building that second factor from the forecast's own band is version 2 work, and section 2's kurtosis says it matters.

**Price impact applies to both lines and is measured for neither.** The ladder is a price taker and Week 8 found a dollar of impact takes three quarters of its P&L; a blind seller at 5.6 MW in every zone-hour would move the price at least as much. The live desk's median cleared step is 13% of the virtual MW NYISO scheduled on its side of the zone-hour (the week of 7 December), which is the first measurement of how far from negligible the desk's MW would be.

**The alpha is modest.** $330 thousand a year on a book whose held-out drawdown was $226 thousand, and $225 thousand a year without the month that made it look better. It is a statement that the forecast adds to selling the premium, with the size of the addition uncertain by a factor of two.

**The question that matters is the one the backtest cannot answer.** Everything here is on the Week 6 quantiles over a window that contained two January markets that overpaid for winter. Whether the ladder earns in a winter the market prices correctly is what the live record is for.
