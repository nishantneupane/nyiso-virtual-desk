# Research note B: The NYISO virtual market from the outside

*Who trades virtuals in New York, where, when, and what they made, reconstructed from two public files and checked against the market monitor to the dollar.* Written 2026-12-01 from 570,218 zone-hours of scheduled virtual load and virtual supply (NYISO's P-59 Zonal Bid Load report), 51,816 hours of NYCA virtual MW offered and scheduled (the P-30 Daily Energy Report), and hourly day-ahead and real-time zonal prices, January 2021 to 30 November 2026. Reproduce with `uv run desk research virtuals`.

## The claim

NYISO does not publish its bid data, masked or otherwise. It does publish, every morning with the day-ahead results, the scheduled virtual load and virtual supply at each of the eleven zones for each hour, and the NYCA totals offered and scheduled. Joined to the zonal prices, those two files reproduce the market monitor's annual virtual-trading table exactly: 1,275 MW of virtual supply earning $0.82/MWh and 1,089 MW of virtual load losing $0.64/MWh in 2024, 1,328 MW at $1.26 and 1,052 MW at $3.38 in 2025, $3.0 million and $45.8 million of gross internal-zone profit. The monitor's figures are therefore not a black box, and the six-year series behind them says three things. Virtual activity sits where congestion is: 325 MW of standing virtual supply in the Hudson Valley, 270 MW of virtual load in New York City, and a virtual supply position in the West that grew from 64 MW to 497 MW as that zone's real-time discount deepened. The money is made in the tails, by virtual load in the months when real time spikes (2022, June and July 2025) and by virtual supply in the one month when day-ahead overshot (January 2026), with 2023 and 2024 earning nothing at all. And convergence has not improved: the hourly gap between the two prices has been a quarter to a third of the price level in every year since 2021, whatever the sign of the annual mean.

## 1. Reproducing the monitor

Gross profit is defined as the monitor defines it: virtual supply earns DA minus RT per MWh scheduled, virtual load earns RT minus DA, before any charges. Internal zones only; virtual imports and exports at the proxy buses are not in these files.

| Year | VS MW/h, ours | VS MW/h, monitor | VS $/MWh, ours | monitor | VL MW/h, ours | monitor | VL $/MWh, ours | monitor | Internal profit $M, ours | monitor |
|---|---|---|---|---|---|---|---|---|---|---|
| 2024 | 1,275 | 1,275 | 0.82 | 0.82 | 1,090 | 1,089 | −0.65 | −0.64 | 2.96 | 3.0 |
| 2025 | 1,328 | 1,327 | 1.26 | 1.25 | 1,052 | 1,051 | 3.38 | 3.39 | 45.83 | 45.8 |

The monitor's all-in totals, $1.8 million in 2024 and $30.3 million in 2025, add the external proxy buses, which lost $1.2 million and $15.5 million. What follows uses our series, which runs six years instead of two.

## 2. Where the virtuals are

![Scheduled virtual MW and gross profit by zone and year](figures/B1-virtuals-by-zone-year.png)

Mean scheduled MW per hour by zone:

| Zone | VS 2021 | VS 2024 | VS 2026 | VL 2021 | VL 2024 | VL 2026 | Net supply 2026 |
|---|---|---|---|---|---|---|---|
| WEST | 64 | 185 | 497 | 233 | 70 | 34 | +463 |
| GENESE | 67 | 103 | 79 | 35 | 34 | 65 | +14 |
| CENTRL | 709 | 76 | 64 | 68 | 123 | 226 | −162 |
| NORTH | 121 | 89 | 52 | 34 | 35 | 79 | −27 |
| MHK VL | 75 | 75 | 90 | 50 | 54 | 44 | +46 |
| CAPITL | 92 | 103 | 131 | 97 | 54 | 74 | +57 |
| HUD VL | 270 | 340 | 325 | 52 | 33 | 36 | +289 |
| MILLWD | 63 | 51 | 57 | 67 | 88 | 96 | −39 |
| DUNWOD | 63 | 58 | 63 | 73 | 120 | 150 | −87 |
| N.Y.C. | 97 | 92 | 98 | 158 | 256 | 270 | −172 |
| LONGIL | 69 | 103 | 82 | 200 | 222 | 188 | −106 |

Three standing positions define the market. The Hudson Valley carries 270 to 350 MW of virtual supply every year and almost no virtual load: a persistent bet that Zone G clears above real time, which note W4 showed it does in the median hour. New York City and Long Island carry 160 to 270 MW of virtual load each: a persistent bet on the real-time premium downstate, where the monitor's own convergence figures show real time exceeding day-ahead. And the West has flipped. In 2021 it carried 233 MW of virtual load against 64 MW of supply; in 2026 it carries 497 MW of supply against 34 MW of load. That is the crowd following the fundamentals of note W4: as the West's real-time price was pushed down by local constraints and marginal losses, the position moved from buying the zone day-ahead to selling it.

The one anomaly is CENTRL in 2021: 709 MW of virtual supply, ten times its level in any other year, earning $5.6 million. It vanished in 2022. One participant's program, by the look of it; the files do not say.

## 3. What they made, and when

![Monthly scheduled MW and gross profit per MWh](figures/B2-monthly-volumes-profit.png)

| Year | VS MW/h | VS $/MWh | VS $M | VL MW/h | VL $/MWh | VL $M | Total $M | $/MWh all |
|---|---|---|---|---|---|---|---|---|
| 2021 | 1,690 | 0.73 | 10.8 | 1,068 | 0.95 | 8.9 | 19.6 | 0.81 |
| 2022 | 1,020 | −0.39 | −3.5 | 1,032 | 5.14 | 46.4 | 43.0 | 2.39 |
| 2023 | 1,437 | 0.64 | 8.1 | 1,207 | −0.76 | −8.0 | 0.1 | 0.00 |
| 2024 | 1,275 | 0.82 | 9.2 | 1,090 | −0.65 | −6.2 | 3.0 | 0.14 |
| 2025 | 1,328 | 1.26 | 14.7 | 1,052 | 3.38 | 31.1 | 45.8 | 2.20 |
| 2026 to Nov | 1,538 | 2.99 | 36.9 | 1,262 | −0.91 | −9.2 | 27.7 | 1.24 |

Two things to read off this. First, the two quiet years earned nothing: $0.1 million on 2.6 GW of hourly positions in 2023, $3.0 million in 2024. Averaged across both sides the virtual market made $0.00 and $0.14/MWh, which is below any plausible charge. Second, the good years were made in single months on one side. Virtual load earned $46 million in 2022, of which $14.7 million came in December (Winter Storm Elliott, $31/MWh) and $9.2 million in August. It earned $31 million in 2025, of which $16 million came in June ($28/MWh) and $20 million in July ($19/MWh), the heat waves. Virtual supply earned $37 million in 2026 through November, of which $29 million came in January alone, at $29/MWh: the week after the 24 January spike, when the day-ahead market overshot real time by $340/MWh for five days (note A, Section 5). That one month is two thirds of the virtual supply side's six-year profit.

The virtual market, seen from outside, is a tail-risk book. Virtual load is a long position in real-time spikes and pays off in the summer and winter extremes; virtual supply is short the same thing and pays off when the day-ahead market over-corrects after one. In between, the net is roughly zero. This is the same shape note A found in the price series, now visible in who holds which side.

By zone, the profit in the two good years was downstate: New York City $13.9 million in 2022 and $17.3 million in 2025, Dunwoodie $8.6 and $8.3 million, Long Island $8.2 and $7.1 million, all of it on the virtual load side at $7 to $11/MWh. In 2026 the city's virtual load lost $8 million and the West's virtual supply made $15.8 million.

## 4. When in the day

![Virtual volume and profit by hour of day](figures/B3-hour-of-day.png)

Scheduled virtual supply peaks at 1,600 MW from 09:00 to 15:00; virtual load peaks at 1,400 MW from 15:00 to 19:00. Net virtual supply is 400 to 530 MW in the morning and falls to 80 MW at 17:00 and 18:00: the crowd is net long real time in the evening ramp and net short it in the morning. Gross profit per MWh, all years, is below $0.60 in every hour from 22:00 to 10:00 and rises through the afternoon to $4.76 at 17:00, where virtual load earned $9.92/MWh and virtual supply lost. In New York City the 17:00 hour earned $14.6/MWh, with virtual load at 280 MW against 110 MW of supply. Note A's single most asymmetric cell, the summer 17:00 hour where day-ahead wins 70 percent of the time and loses $21.5/MWh on average, is exactly where the virtual load book is largest and best paid.

The NYCA files add the offered side. Across the six years 1.5 to 2.1 GW of each type was offered per hour and 66 to 74 percent of virtual load and 73 to 85 percent of virtual supply cleared. Clearing shares rose in 2026 (74 and 85 percent), which is consistent with bids placed closer to the expected price, or a less contested book.

## 5. Convergence, by the monitor's two statistics

![Convergence by zone and year](figures/B4-convergence-by-zone-year.png)

The monitor reports two numbers per zone-year: the percentage difference between the mean day-ahead and mean real-time price, and the mean absolute hourly difference. Ours:

| Zone | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | mean abs. diff. 2021 → 2026, $/MWh | as % of RT price, 2021 → 2026 |
|---|---|---|---|---|---|---|---|---|
| WEST | +0.5% | +1.1% | +5.3% | +3.1% | +2.2% | +10.0% | 10.8 → 16.9 | 35 → 33 |
| CENTRL | +1.1% | −3.4% | +1.2% | +1.7% | +0.1% | +6.2% | 8.7 → 17.1 | 30 → 29 |
| NORTH | −3.6% | −3.2% | +4.4% | +0.3% | +0.6% | +7.0% | 12.4 → 17.4 | 53 → 30 |
| CAPITL | +1.0% | −2.5% | +5.3% | +3.9% | +2.8% | +6.3% | 12.0 → 18.3 | 27 → 30 |
| HUD VL | +1.6% | −2.8% | +4.3% | +3.4% | +0.8% | +5.8% | 9.2 → 19.0 | 23 → 30 |
| N.Y.C. | +0.1% | −3.1% | +1.6% | 0.0% | −2.4% | +5.0% | 9.9 → 19.8 | 23 → 30 |
| LONGIL | −1.3% | −2.3% | −0.6% | +3.0% | −1.9% | +2.3% | 19.3 → 19.0 | 35 → 29 |

The monitor's text for 2025 says day-ahead ran 0.4 to 2.3 percent above real time from the West to the Capital zone, the Central zone showed a 0.7 percent real-time premium, and the city and Long Island showed real-time premiums of 4.7 and 5.6 percent. Ours agree on every sign and on the ranking, and give the downstate premiums at about half the monitor's size (2.4 and 1.9 percent). The difference is almost certainly weighting: a load-weighted annual mean, which the monitor's figure appears to use, gives more weight to the peak hours where the real-time premium lives. Treat the two as the same statistic computed two ways rather than a disagreement.

Read across the years: the sign of the annual gap moves with the regime (real-time premium in the gas-shock year 2022, day-ahead premium in the quiet years 2023 to 2024, mixed in 2025, a 5 to 10 percent day-ahead premium in 2026 driven by January), but the hourly dispersion does not move at all. The mean absolute gap was 23 to 35 percent of the real-time price in 2021 and 29 to 33 percent in 2026, with 2024 the low year at 23 to 27 percent. In dollars it doubled, from about $10 to about $19/MWh, because prices doubled. The one zone that converged is the North, from 53 percent to 30 percent, which is the Central East story of note W4 seen from the other side. Six years and a few billion dollars of virtual positions have not narrowed the hourly gap between the two markets. That is not a criticism of the traders; it is what a market that prices unforecastable real-time events looks like, and it is the reason a virtual desk that sizes on the median will be wrong.

## 6. Does the crowd know something?

![Mean DA minus RT by quintile of the net virtual position](figures/B5-net-position-vs-dart.png)

Sort every zone-hour into quintiles of the crowd's net virtual position (scheduled virtual supply minus virtual load, as a share of the zone's scheduled bid load) and look at what the spread then did:

| Zone | Most net virtual load | 2 | 3 | 4 | Most net virtual supply |
|---|---|---|---|---|---|
| N.Y.C. | −3.13 (−429 MW) | −1.47 | +0.81 | +2.10 | +1.10 (+143 MW) |
| LONGIL | −0.21 | −1.75 | −1.59 | −0.66 | +2.59 |
| DUNWOD | −4.04 | +0.25 | +0.95 | +2.52 | +1.82 |
| MILLWD | −3.31 | −1.37 | +0.96 | +3.77 | +1.54 |
| WEST | −1.00 (−214 MW) | +0.99 | +1.22 | +3.49 | +2.81 (+476 MW) |
| CENTRL | +0.19 | +0.27 | −0.83 | +1.31 | +1.23 |

Mean DA minus RT in $/MWh; each cell is about 10,400 hours. In the city, the hours when the crowd was most net long real time (quintile 1) delivered a mean real-time premium of $3.13, and the hours when it was most net short delivered a day-ahead premium of $1.10: a $4.2/MWh swing from one end to the other, and the same shape in Dunwoodie, Millwood and the West. The median is positive in every cell, between $1 and $3.8. So the crowd's position says nothing about the typical hour and quite a lot about the mean, which is to say about the tail hours. The position is informative in exactly the way the P&L in Section 3 is earned.

Two cautions. The position moves the price it predicts: a large net virtual load raises the day-ahead price, which should make the day-ahead premium larger, not smaller, so the negative means in quintile 1 are if anything understated as evidence. And the scheduled position is public at 11:00 on D−1, after the 05:00 close, so it cannot be a feature for day D. The position is persistent day to day, which makes the previous day's schedule a legitimate pre-close feature, and Week 6 should test it.

## 7. What this note does not claim, and what comes next

Gross means gross. NYISO's virtual transaction charges and the uplift allocated to virtuals are not in these files; the monitor's totals are before them too. At $0.50/MWh (the assumption in note A) the 2023 and 2024 books lost money.

The net-scheduled-load figure the monitor reports (net day-ahead schedules at 95 to 96 percent of actual load in the daily peak hour) does not reconcile with the P-30 totals as I read them, which give 103 to 106 percent. The monitor's physical-load numerator is defined differently and the difference is not resolved here; the table is in `figures/B-net-scheduled-load.csv` and should not be quoted.

The quintile test in Section 6 is descriptive. It pools six years and all hours and says nothing about whether the relationship is stable or exploitable after charges.

Next: Week 6, the forecast models. Three things from this note go into them. The previous day's net virtual position by zone as a feature. The hour-of-day structure of Section 4, which says the model has to be good at 13:00 to 19:00 and can be mediocre overnight. And the regime lesson of Section 3: a strategy that was flat in 2023 and 2024 and made all its money in four months is what the public data says the whole virtual market is, and a desk that cannot show it would have held those four months should not claim an edge.
