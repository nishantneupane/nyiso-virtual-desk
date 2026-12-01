# Week 7: Bid logic and the simulator

*A fixed ladder of virtual supply and virtual load bids built from the Week 6 quantiles, cleared against the actual day-ahead price, settled on the hourly integrated real-time price, charged $0.50 per MWh, and scored over 1,795 days.* Written 2026-12-01. The backtest ran once; nothing in it was changed after the first result. Reproduce with `uv run desk sim backtest`; a day's bid sheet with `uv run desk sim bids --day 2026-07-01`.

## The claim

A ladder with nine fixed numbers, placed on the walk-forward quantiles of Week 6, nets $1.30 per cleared MWh after charges from January 2022 to November 2026, with a Sharpe ratio of 1.1, a hit rate of 57%, a maximum drawdown of $485 thousand and a worst day of −$238 thousand, and none of the nine numbers was tuned on the test window. The money is not where a Sharpe ratio suggests. The best 1% of days, eighteen of them, carry 97% of the P&L; January 2026 alone carries 59%; without that month the desk earns $0.54 per MWh at a Sharpe of 0.8 and loses money in 2025. The hours the forecast band covered earned $11.1 million and the hours it did not gave back $8.1 million. Virtual supply is where the P&L is; virtual load barely covers its charges because the day-ahead price that lets a load bid in knows something the 05:00 forecast does not. Week 8 has to say what part of this is an edge and what part is a short position in winter tail risk that has so far been paid.

## 1. From quantiles to bids

The forecast for each zone-hour is nine quantiles of the real-time price, issued before the 05:00 close on the day before. The ladder turns them into two stepped curves.

| Side | Step | Offer or bid price | Clears when | Earns per MWh |
|---|---|---|---|---|
| Virtual supply | 1 | q60 + $0.50 | DA ≥ price | DA − RT − $0.50 |
| Virtual supply | 2 | q75 + $0.50 | DA ≥ price | DA − RT − $0.50 |
| Virtual supply | 3 | q90 + $0.50 | DA ≥ price | DA − RT − $0.50 |
| Virtual load | 1 | q40 − $0.50 | DA ≤ price | RT − DA − $0.50 |
| Virtual load | 2 | q25 − $0.50 | DA ≤ price | RT − DA − $0.50 |
| Virtual load | 3 | q10 − $0.50 | DA ≤ price | RT − DA − $0.50 |

A supply step at the a-quantile sells day-ahead only when the market pays more than the price the forecast thinks real time will stay under with probability a. The steps stack: when the DA clears above q90, all three supply steps are in. The supply levels sit above one half and the load levels below it, so at most one side clears in any zone-hour. The charge is built into the price, so a step that clears has already paid for itself at the forecast's own odds.

**Sizing by conditional value at risk.** Each step gets MW = min(5 MW, $250 / CVaR), where CVaR is the forecast's expected loss per MWh in its worst 5%, evaluated at the offer price (the clearing price can only be better). For a supply step that is E[RT | RT ≥ q95] − q_a; for a load step, q_a − E[RT | RT ≤ q05]. The mean beyond the outermost quantile is extrapolated with an exponential tail fitted to the last gap, E[RT | RT > q95] = q95 + (q95 − q90)/ln 2. Steps that size under 1 MW are not placed. The nine numbers are the three supply levels, the three load levels, the $250 budget, the 5 MW cap and the 1 MW floor; the $0.50 charge is the plan's assumption (section 2). They were written into `sim/ladder.py` before the backtest ran and the backtest ran once.

Two things are known against this design before any result. The Week 6 tails are thin: the 90% band holds 82% of outcomes, so the CVaR understates the risk by something like a fifth. And the ladder is a price taker: its MW do not move the DA price. Week 8 measures both.

## 2. Clearing, settlement and charges

**Clearing** is against the posted zonal DA LBMP. NYISO virtuals are zonal, up to three virtual supply and three virtual load bids per zone, so the ladder fits the market's own shape.

**Settlement** is on NYISO's hourly integrated zonal real-time LBMP, the hourly file in the store. The plan said to integrate the 5-minute prices over the hour; checking that against the hourly file is instructive. NYISO's real-time dispatch does not run on a clean five-minute grid, and some hours post 13 or 14 intervals. A plain mean of the posted 5-minute prices misses the hourly file by $0.75 per MWh on average in July 2025 and by up to $260 in a spike hour; weighting each interval by how long it lasted until the next brings the average miss to $0.36, $0.38 and $1.43 in July 2025, January 2026 and December 2022, with single hours still off by $157, $54 and $389. The posted hourly file is what settles, so the simulator uses it, and `settle.hourly_integrated_from_5min` keeps the duration-weighted rebuild for the live desk's intraday view.

**Charges** are $0.50 per cleared MWh, the plan's conservative placeholder. The market monitor's State of the Market reports do not give a per-MWh figure; their virtual profitability tables are explicitly gross of "any other related costs or charges to virtual traders" (footnote 233 of the 2025 report). The gross P&L here is $1.80 per MWh, so the breakeven charge is $1.80; Week 8 runs the sensitivity.

**What the simulator does not do.** It does not model partial clearing, price impact, bid caps, or the credit and collateral a real virtual position needs. It does not use the DA price for anything but the clearing test, which is the plan's rule.

## 3. The P&L

![Cumulative P&L and drawdown](figures/W7-1-cumulative-pnl.png)

Over 1,795 days the ladder placed 2.82 million steps, of which 18.5% cleared, for 2.34 million MWh, about 1,300 MWh a day or 54 MW in an average hour, a few percent of the 2,500 MW the scheduled virtual market carries.

| | Net of charges |
|---|---|
| Total P&L | $3,039,530 |
| Gross P&L, before the $1.17 million of charges | $4,207,632 |
| P&L per cleared MWh | $1.30 (gross $1.80) |
| Hit rate, cleared steps | 57.2% |
| Hit rate, days with a cleared MWh | 58.3% |
| Mean daily P&L, standard deviation | $1,693, $28,833 |
| Sharpe ratio, daily, annualised by √365 | 1.12 |
| Maximum drawdown | $485,209, 14 January to 26 February 2022, recovered 15 September 2022 |
| Worst day | 16 January 2022, −$237,780 |
| Best day | 28 January 2026, +$659,894 |
| Share of P&L in the best 1% of days (18 days) | 96.7% |
| P&L of the other 1,777 days | $99,704 |

By year:

| Year | Cleared MWh | Net P&L | Per MWh | Hit rate | Sharpe | Max drawdown | Worst day |
|---|---|---|---|---|---|---|---|
| 2022 | 492,902 | $152,154 | $0.31 | 0.58 | 0.29 | $485,209 | 16 Jan, −$237,780 |
| 2023 | 515,643 | $587,802 | $1.14 | 0.55 | 2.61 | $156,755 | 5 Sep, −$111,526 |
| 2024 | 482,329 | $280,109 | $0.58 | 0.57 | 1.00 | $248,967 | 29 Apr, −$134,719 |
| 2025 | 436,959 | −$36,247 | −$0.08 | 0.55 | −0.12 | $461,686 | 24 Jun, −$122,553 |
| 2026 to Nov | 408,372 | $2,055,712 | $5.03 | 0.61 | 2.16 | $243,846 | 24 Jan, −$164,975 |

**The shape of it.** The cumulative curve is a staircase: a drawdown in the first two months, a slow climb through 2023, a step in January 2024, a flat and then falling 2025, and a single step in January 2026 that is larger than everything before it. The median day makes $1,168 and the middle half of days sit between −$3,051 and +$6,234; the 1st and 99th percentiles are −$60,596 and +$59,295. Of the eighteen best days, five are 26 to 30 January 2026 and together make $1.91 million; fifteen of the eighteen fall in December, January or February. January 2026 nets $1,789,382. Without it the desk makes $1,250,147 on 2.30 million MWh, $0.54 per MWh, at a Sharpe of 0.78, with the same drawdown.

What January 2026 was is in note B: the month in which scheduled virtual supply across the market earned $29 million, because the day-ahead market priced a cold-snap risk that real time did not deliver at the same level. The ladder's supply steps cleared into that premium, 26,088 MWh at $67.66 per MWh, and the q90 step alone, 6,539 MWh, made $1.08 million. The Week 6 note found the model's largest skill against yesterday's DA in the same month (0.55). Both say the same thing: the edge is largest when the day-ahead market is most afraid.

## 4. Where it comes from

**By side and step.** Virtual supply is the desk.

| Side, step | Clear rate | Cleared MWh | Net P&L | Per MWh | Hit rate | Share of P&L |
|---|---|---|---|---|---|---|
| VS q60 | 45.0% | 886,409 | $694,412 | $0.78 | 0.62 | 23% |
| VS q75 | 24.2% | 481,647 | $775,179 | $1.61 | 0.64 | 26% |
| VS q90 | 6.8% | 139,499 | $1,433,839 | $10.28 | 0.67 | 47% |
| VL q40 | 23.2% | 535,303 | $70,796 | $0.13 | 0.44 | 2% |
| VL q25 | 10.3% | 240,253 | $37,863 | $0.16 | 0.46 | 1% |
| VL q10 | 2.3% | 53,095 | $27,439 | $0.52 | 0.47 | 1% |

Supply earns $1.93 per MWh on 1.51 million MWh with a Sharpe of 1.08 on its own; load earns $0.16 on 0.83 million MWh with a Sharpe of 0.25. The q90 supply step, which clears in 7% of zone-hours, makes 47% of the money on 6% of the MWh. Every step is positive after charges, but the three load steps are within a dollar of zero and are negative in four zones.

![By zone and side](figures/W7-2-by-zone-side.png)

**By zone.** Supply earns between $1.41 (the city) and $2.76 (West) per MWh and is positive everywhere; load loses in West, Hudson Valley, Millwood and Dunwoodie and earns $1.27 on Long Island. The zone totals run from $0.98 (Dunwoodie) to $1.81 (Long Island), with the three lower-Hudson zones and the city at the bottom. The pattern of note A holds: the day-ahead premium that supply collects is a statewide phenomenon, and the zones where real time is most explosive are where the premium is thinnest after the tail is paid.

![By hour of day](figures/W7-3-by-hour.png)

**By hour.** The plan built the model to be good from 13:00 to 19:00, and Week 6 showed its skill there is as high as anywhere. The money disagrees.

| Block | Cleared MWh | Net P&L | Per MWh | VS per MWh | VL per MWh |
|---|---|---|---|---|---|
| Night 00-05 | 585,065 | $679,726 | $1.16 | $1.88 | $0.44 |
| Morning 06-12 | 709,925 | $1,344,160 | $1.89 | $2.54 | $0.49 |
| Afternoon 13-19 | 675,572 | $467,783 | $0.69 | $1.10 | −$0.41 |
| Evening 20-23 | 365,644 | $547,861 | $1.50 | $2.43 | −$0.23 |

The afternoon block earns the least per MWh and hours 17 and 19 are net negative. Forecast skill is a ratio; the P&L is a difference, and the afternoon is where the differences are large. The afternoon's tail hours lost $3.45 million, more than any other block, against the premium its covered hours collected. The morning block, where the day-ahead price is set with the most information still to come, is where the ladder earns most.

**By season.** Winter earns $4.41 per MWh on 493,186 MWh and 72% of the P&L; spring $0.53, autumn $0.62, summer $0.24. Winter supply earns $8.58 per MWh and supply outside winter $0.47.

**Against the crowd.** Note B measured the scheduled virtual market's gross P&L per MWh from the P-59 files, to the dollar of the monitor's table. On the same gross basis, the ladder's supply beats the market's supply in four of five years and its load is a coin flip.

| Year | Ladder VS, gross $/MWh | Market VS | Ladder VL | Market VL |
|---|---|---|---|---|
| 2022 | 0.68 | −0.39 | 1.07 | 5.14 |
| 2023 | 3.05 | 0.65 | 0.78 | −0.76 |
| 2024 | 1.59 | 0.82 | −0.18 | −0.65 |
| 2025 | 0.76 | 1.26 | −0.76 | 3.38 |
| 2026 to Nov | 6.80 | 2.99 | 2.08 | −0.91 |

The market's load side made its money in 2022 and 2025, the two years the ladder's load side did worst. Whoever is on the other side of that trade is reading something, probably the gas market and the generation outage list, that the 05:00 panel does not carry.

## 5. Tail risk: inside the band and outside it

![Monthly P&L by outcome](figures/W7-4-monthly-tail.png)

Each cleared step is labelled by where real time landed against the forecast's 90% band. The split is the whole story of the desk.

| Outcome | Cleared MWh | Net P&L | Per MWh | Hit rate |
|---|---|---|---|---|
| Inside the 90% band | 1,802,879 (77%) | $11,108,325 | $6.16 | 0.68 |
| Tail event, outside it | 533,326 (23%) | −$8,068,795 | −$15.13 | 0.20 |

Inside the band the ladder is a premium collector at $6.16 per MWh; in the tail it pays $15.13 per MWh. The tail is 18% of placed steps, as the Week 6 calibration said, but 20% of cleared supply steps and 27% of cleared load steps: the clearing test tilts the desk into the tails, and tilts the load side harder. By year the tail gives back 96% of what the band earned in 2022, 102% in 2025, and 29% in 2023; 2026's band earned $3.3 million and its tail took $1.3 million.

**The worst days.** Every one of the ten worst days is a supply day whose loss is entirely tail hours.

| Day | Net P&L | Cleared MWh | Max RT, $/MWh | What happened |
|---|---|---|---|---|
| 16 Jan 2022 | −$237,780 | 1,661 | 1,297 | Winter morning; RT $1,142 at 02:00 and $1,240 at 06:00 against a q95 of $172 and $152 and a DA of $119 to $154; all eleven zones |
| 24 Dec 2022 | −$188,371 | 392 | 3,121 | Winter Storm Elliott; the CVaR had already cut the steps to a quarter of their size |
| 24 Jan 2026 | −$164,975 | 364 | 2,053 | The cold snap, two days before the January 2026 money |
| 29 Apr 2024 | −$134,719 | 2,245 | 1,892 | Spring outage season, Long Island |
| 24 Jun 2025 | −$122,553 | 1,436 | 3,871 | The June 2025 heat; Central |
| 5 Sep 2023 | −$111,526 | 1,957 | 887 | Late-summer heat, North |

The 16 January 2022 day is the one to study. The ladder was fourteen days old, the model had one year of history and no January 2022 in it, the overnight hours cleared supply at a DA of $119 to $136 against a forecast whose 95% quantile sat at $172 to $186, and real time printed $1,142 at 02:00. Nothing in the 05:00 information set said so; the day-ahead price did not say so either. That is what a 5% quantile that is really a 9% quantile costs when it is wrong by a factor of six.

## 6. Adverse selection

![Adverse selection](figures/W7-6-adverse-selection.png)

The plan asked for this to be measured: conditional on a supply bid clearing, because the DA came in high, real time tends to come in higher than its unconditional expectation. The table compares, for each step, the chance it is in the money if the forecast is calibrated against the share of cleared steps that actually were, and the mean of real time minus the forecast median over every placed step against the same mean over the steps that cleared.

| Step | Nominal P(in the money) | Realised on cleared steps | RT − median, all steps | RT − median, cleared | Mean DART paid |
|---|---|---|---|---|---|
| VS q60 | 0.60 | 0.64 | +$4.4 | +$12.9 | +$1.9 |
| VS q75 | 0.75 | 0.66 | +$4.6 | +$19.2 | +$3.3 |
| VS q90 | 0.90 | 0.69 | +$5.1 | +$32.8 | +$12.9 |
| VL q40 | 0.60 | 0.48 | +$5.4 | −$7.4 | −$0.7 |
| VL q25 | 0.75 | 0.49 | +$5.4 | −$10.3 | −$0.7 |
| VL q10 | 0.90 | 0.50 | +$5.4 | −$14.6 | −$1.0 |

Three readings. First, the day-ahead price is informative about the day in a way the 05:00 panel is not. When the DA clears above the q90, real time comes in $33 above the forecast median on average, against $5 unconditionally; the step that should be right nine times in ten is right seven. The market that sets the DA at 11:00 has six more hours of information and the 05:00 forecast cannot see it. Second, the supply steps survive it because the DA pays for the risk: the q90 step is paid a mean DART of $12.90 and keeps $10.28 after charges. Third, the load steps do not survive it. When the DA comes in below the q40, real time comes in $7 below the median; every load step is a coin flip once it clears, and its $0.13 to $0.52 per MWh is what is left of the premium after the coin lands. The right-skew of real-time prices that makes the mean sit $5 above the median is what the load side was meant to collect, and the clearing test takes it away.

## 7. Sizing

![Sizing over time](figures/W7-5-sizing.png)

The 5 MW cap binds on 87% of placed steps; the mean step is 4.74 MW. The CVaR budget cuts the supply steps to 3.1 MW on average in January 2026, 3.6 MW in January and December 2022 and 3.9 MW in January 2025, and it does so from the forecast alone, before the month's prices are known. On Elliott's day it had cut the day's cleared volume to 392 MWh, a quarter of a normal day, which is why the second-worst day is a third smaller than the first. It never cuts the load steps, because the lower tail of a real-time price is bounded in practice and the forecast's q05-q10 gap stays small. With a budget of $250 and a cap of 5 MW the sizing is mostly the cap; the budget only matters in the months that matter, which is the point of it, but a desk that wanted the CVaR to govern would set the cap higher and the budget lower, and that is a Week 8 choice to be made on a declared window.

## 8. What this note does not claim, and what comes next

**Not a track record.** This is a paper P&L on walk-forward forecasts with a fixed ladder, honest in the sense the plan defines: no parameter was chosen after seeing the result, and the ladder ran once. It is not live, it assumes every cleared MW cleared in full at no price impact, and the $0.50 charge is a placeholder with a $1.80 breakeven.

**Not a Sharpe of 1.1 in any useful sense.** Eighteen days carry the P&L and one month carries 59% of it. The honest summary for a reader who wants a number is the ex-January-2026 one: $0.54 per MWh, Sharpe 0.8, one losing year in five, and a drawdown that took eight months to recover.

**A short position in tail risk, so far paid.** The ladder collects a premium inside the forecast band and pays it back in the tail; the net is positive over five years because the premium was large in the winters of 2022, 2024 and 2026 and the tails were survivable. Whether it stays positive depends on the next winter, and the Week 6 tails being thin means the CVaR that bounds the position is about a fifth too small.

**Virtual load as built does not work.** Every load step is a coin flip after clearing. Dropping it, or trading it only where it earns (Long Island, the night), would improve every number in this note, and that is exactly the kind of decision Week 8 must make on a development window and report on a held-out one, not here.

**Week 8.** The plan's risk and robustness week: regime splits (Zone J before and after CHPE, winter and summer, with and without Elliott); sensitivity to charges from $0 to $2 and to partial clearing; a shuffle-the-target leakage test on the model; the tail-risk accounting this note began, stated as a bound; and a frozen live configuration, chosen on 2022 to 2023 and reported on 2024 to 2026, for the Week 9 desk to run.
