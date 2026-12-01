# Week 6: Forecast models, version 1

*Quantiles of tomorrow's hourly real-time price at each zone, issued before 05:00 on the day before, scored out of sample against four honest baselines over 59 months.* Written 2026-12-01 from a point-in-time feature panel of 570,240 zone-hours (January 2021 to 30 November 2026), with models refit on the first of every month from January 2022 on all earlier data. Reproduce with `uv run desk model build`, `load`, `price`, `evaluate`.

## The claim

One model, refit on the first of every month from January 2022 to November 2026 and never shown the month it predicts, beats all four baselines on every zone, in every one of the 55 zone-years, and in 56 of 59 months. Against the strongest baseline, yesterday's day-ahead price with its own error distribution, the pinball loss falls by 18 to 22% depending on the zone, by 21% in the 13:00 to 19:00 block, and by 36% in 2026. The project's accuracy bar is cleared. Its calibration bar is half cleared: the median is honest, undercut 51% of the time overall and within four points of 50% in every zone, every block and every year but 2023; the tails are not, and the 90% band holds 82% of outcomes in every year. The model's largest input is yesterday's DA curve and its second the overnight fuel mix; the two feeds it lacks, generation outages and the gas price, are the ones the 2023 miss points at.

## 1. What the model is allowed to know

The bid deadline is 05:00 ET on D-1. Everything below is public before it; the panel builder writes the rule for each feed as a SQL filter on the stored publish time, and on two sampled days the panel matches `pit.build_information_set`, the audited per-day information set from Week 2, to the cent.

| Feed | Public at | Enters the panel as |
|---|---|---|
| DA zonal prices and components | 11:00 on the day before the operating day | yesterday's price at the same hour (`da_lag1`), the day before (`da_lag2`), yesterday's energy, congestion and loss components, yesterday's daily mean and max, yesterday's spread to the West, the trailing 7-day same-hour mean |
| DA limiting constraints | 11:00 D-1 | yesterday's sum of shadow prices at the same hour by corridor (Central East, Dunwoodie-Sprain Brook, New York City, Long Island, Lower Hudson Valley, Upstate, external schedules), the count of binding facilities, the hours Central East bound yesterday |
| Scheduled virtual load and supply by zone (P-59) | 11:00 D-1 | yesterday's virtual load, virtual supply, net position and its share of bid load, at the same hour |
| RT hourly prices | hour end + 15 min | the last complete day (`rt_lag2`) and the two before it, the same hour last week, trailing 7- and 28-day same-hour mean, 7-day std and max, yesterday's 00:00-04:00 mean and its gap to yesterday's DA (`dart_morning_lag1`), trailing DART means |
| Actual zonal load | hour end + 10 min | D-2 same hour, last week, trailing 7-day mean, yesterday's 00:00-04:00 mean |
| NYISO zonal and system load forecast | the file's own publish time, about 07:00 daily | the latest vintage before the close, which is the D-2 file: the forecast for D, the forecast for D-1 in the same file and the change, the miss of that file against the actual 00:00-04:00 load of D-1, the miss two days ago |
| Open-Meteo archived forecasts at the zone's station | interval - 2 days + 6 h | temperature, dew point, wind, cloud, radiation at the hour, the day's forecast max and min, Central Park temperature for every zone; lead 1 never qualifies |
| BTM solar forecast | 07:55 on D-1, after the close | only the forecast for D-1 qualifies, carried as a lag |
| Fuel mix, 5-minute | interval end + 10 min | yesterday's 00:00-04:45 mean MW of nuclear, wind, hydro, gas, dual fuel, other renewables; wind MW at the same hour on D-2 |
| Calendar | | hour, weekday, month, day-of-year sine and cosine, federal holiday, off-day |
| Our own load forecast | built from the rows above | the walk-forward forecast of section 3 and its gap to NYISO's |

Seventy-seven features in all. Nothing observed on D itself is in the panel except the targets: hourly real-time price (`rt`), day-ahead price (`da`, an outcome for the simulator, never a feature) and actual load (`load_act`, the load model's target). Two feeds are missing on purpose: the generation outage forecast, which NYISO publishes without history (we began archiving it on 30 November 2026), and Henry Hub, which needs an EIA key; yesterday's DA energy component and the morning's nuclear MW stand in for both.

## 2. The protocol

**Walk-forward by month.** For every month from January 2022 to November 2026 a model is fit on all panel rows from January 2021 up to the last day of the previous month and predicts every hour of the month. That is 59 refits, an expanding window from 12 to 71 months of history. Nothing from a test month, or any later month, is used to fit, select or tune the model that predicts it.

**Fixed before the first run.** LightGBM with the quantile objective, learning rate 0.05, 31 leaves, at least 300 rows per leaf, 80% feature and 70% row subsampling, L2 regularisation 5, 300 rounds, one booster per quantile level. The nine levels are 5, 10, 25, 40, 50, 60, 75, 90 and 95%. Predicted quantiles are sorted within each row so they cannot cross. The eleven zones are pooled into one model with the zone as a categorical feature. These were chosen once from experience, not from the results; version 2 may tune them, on a development window that will be named.

**Four baselines, all honest at the close.** Each is a point from the past plus the empirical quantiles of that point's own errors over the trailing 56 days, by zone and hour block, with the error window ending on D-2 (the last day whose real-time price was known before the close).

| Baseline | Point |
|---|---|
| persistence | real-time price at the same hour on D-2, the last complete real-time day |
| last week | real-time price at the same hour on D-7 |
| seasonal | trailing 28-day mean of the real-time price at the same hour, ending D-2 |
| DA lag 1 | yesterday's day-ahead price at the same hour, posted 11:00 on D-2 |

The fourth is the one to beat. It is the market's own price for a day that looks like tomorrow, and it is what a trader with no model would anchor on.

**Scores.** Pinball loss averaged over the nine levels is the proper score for a set of quantiles (a discrete CRPS) and is the headline number, in $/MWh. Skill against a baseline is one minus the ratio of pinball losses. The absolute error of the median, and the share of outcomes inside the 50% and 90% intervals, are the readable companions; reliability is the share of outcomes at or below each predicted quantile against its nominal level.

## 3. A zonal load forecast from archived weather

NYISO publishes a zonal load forecast every morning. The version the desk can use for D is the one posted on D-2, two days out. The question for a weather-based model of our own is whether lead-2 archived forecasts from a free source, plus the lagged loads, can match it.

The model is the same engine with an L2 objective (63 leaves, 400 rounds), refit monthly, with no NYISO forecast among its inputs: calendar, zone, the station's lead-2 temperature, dew point, wind, cloud and radiation, the day's forecast max and min, Central Park temperature, the zone's load at the same hour on D-2 and D-7, its trailing 7-day same-hour mean, yesterday's 00:00-04:00 mean, system load on D-2, and yesterday's BTM solar forecast.

![Zonal load MAPE: NYISO against our weather model](figures/W6-6-load-mape.png)

Mean absolute percentage error, out of sample 2022 to November 2026:

| Zone | Ours | NYISO (D-2 file) | Same hour last week |
|---|---|---|---|
| WEST | 3.6 | 3.7 | 7.3 |
| GENESE | 4.9 | 4.1 | 10.5 |
| CENTRL | 5.0 | 5.2 | 10.7 |
| NORTH | 4.3 | 4.4 | 5.8 |
| MHK VL | 6.6 | 9.4 | 12.7 |
| CAPITL | 5.2 | 4.7 | 10.9 |
| HUD VL | 5.8 | 5.7 | 12.7 |
| MILLWD | 7.4 | 5.9 | 13.7 |
| DUNWOD | 5.1 | 4.1 | 10.1 |
| N.Y.C. | 2.8 | 2.3 | 8.1 |
| LONGIL | 4.7 | 3.8 | 10.9 |
| All zone-hours | 5.0 | 4.9 | 10.3 |
| System (sum of zones) | 2.9 | 2.9 | |

Three findings. First, a free weather archive and lagged loads get within 0.2 points of NYISO's file on average and beat it in the Mohawk Valley, Central, North and West, where NYISO's zonal forecasts are weakest. Second, NYISO's file is better where it matters most for the price, in the city (2.3 against 2.8) and on Long Island (3.8 against 4.7), and in the afternoon block (5.4 against 5.9). Third, NYISO's zonal forecast runs low: its mean bias is −34 MW per zone-hour, −61 MW in the city and −68 MW in Central, against +3 MW for ours. That is consistent with behind-the-meter solar and other adjustments entering its forecast differently from the actual-load file, and it means the file's miss has a predictable component. Both forecasts and their gap go into the price model; the forecast's own gain share there says how much the price model cares (section 7).

The model leans on the lags, not the weather: the two load lags carry 83% of the split gain and all weather variables together under 3%. Most of the weather signal is already in D-2's load, and before January 2024 the archive carries temperature only. A model that takes the weather seriously (degree-hours, humidity, a longer forecast history) is a Week 8 item if the price model asks for it.

## 4. The price quantiles against the baselines

![Pinball loss by zone, model against four baselines](figures/W6-1-pinball-by-zone.png)

Out of sample, January 2022 to November 2026, 473,880 zone-hours. Pinball loss is the mean over the nine levels, in $/MWh; lower is better. Skill is against the DA lag 1 baseline, the strongest of the four in every zone.

| Zone | Model | DA lag 1 | Seasonal | Persistence | Last week | Skill vs DA lag 1 |
|---|---|---|---|---|---|---|
| WEST | 4.99 | 6.40 | 7.27 | 8.09 | 8.98 | 0.22 |
| GENESE | 5.04 | 6.40 | 7.52 | 8.33 | 9.18 | 0.21 |
| CENTRL | 5.14 | 6.58 | 7.78 | 8.62 | 9.46 | 0.22 |
| NORTH | 5.93 | 7.35 | 8.29 | 9.64 | 10.44 | 0.19 |
| MHK VL | 5.33 | 6.83 | 8.09 | 8.90 | 9.79 | 0.22 |
| CAPITL | 6.64 | 8.51 | 10.32 | 11.29 | 12.80 | 0.22 |
| HUD VL | 5.64 | 7.14 | 9.09 | 9.71 | 10.99 | 0.21 |
| MILLWD | 5.83 | 7.36 | 9.38 | 10.05 | 11.33 | 0.21 |
| DUNWOD | 5.89 | 7.44 | 9.49 | 10.19 | 11.45 | 0.21 |
| N.Y.C. | 6.12 | 7.71 | 10.00 | 10.72 | 12.12 | 0.21 |
| LONGIL | 7.46 | 9.06 | 11.22 | 12.77 | 14.31 | 0.18 |
| All | 5.82 | 7.34 | 8.95 | 9.85 | 10.99 | 0.21 |

The ordering of the baselines is itself a finding: yesterday's DA price beats a 28-day mean, which beats the last complete real-time day, which beats last week. Real-time prices in New York carry little week-to-week memory; what they carry is the level the DA market set yesterday. The model's median is $15.9 from the outcome on average against $18.6 for yesterday's DA.

**By year.** Skill against DA lag 1 is 0.12 in 2022, 0.18 in 2023, 0.22 in 2024, 0.17 in 2025 and 0.36 in 2026. The first year is the weakest everywhere: the model was fitted on twelve to twenty-three months, all of them 2021, and the winter of 2022 priced gas at levels its history had never seen. Every one of the 55 zone-years is positive against every baseline; the lowest three are MILLWD, DUNWOD and HUD VL in 2022, at 0.10 against DA lag 1.

**By month.** Of 649 zone-months the model loses to persistence or last week in none, to the seasonal mean in 16 and to DA lag 1 in 29, all inside five months: January 2022 (7 zones), April 2022 (8), June 2022 (1), November 2022 (5) and March 2023 (8). Nothing since. Over all zones together it beats every baseline in 56 of 59 months; the three exceptions are January 2022, April 2022 and March 2023, by 0.14, 0.02 and 0.01 against DA lag 1.

![Monthly pinball loss, all zones](figures/W6-3-monthly-pinball.png)

The gap is widest in the months that moved. In January 2026, the month in which virtual supply earned $29M (note B), the model's pinball was $16.3 against $36.3 for DA lag 1, a skill of 0.55 in every zone; July 2026 was $8.6 against $14.5, December 2022 $22.5 against $30.2. The baselines' quantiles come from a 56-day window that is still quiet when a spike month begins; the model sees the overnight fuel mix, yesterday's real-time morning and the load forecast's day-over-day change, which move first. The edge is not uniform across spike months: June 2025 was $11.5 against $12.3, a skill of only 0.06, and July 2025 $10.1 against $14.0, 0.28.

## 5. Is the calibration honest?

![Reliability by year and miscalibration by zone](figures/W6-2-reliability.png)

Reliability is the share of real-time outcomes at or below each predicted quantile. An honest 5% quantile is undercut 5% of the time.

| Nominal, % | 5 | 10 | 25 | 40 | 50 | 60 | 75 | 90 | 95 |
|---|---|---|---|---|---|---|---|---|---|
| Empirical, all 2022-2026 | 9.3 | 15.2 | 29.5 | 42.9 | 51.5 | 59.9 | 71.8 | 84.9 | 91.3 |
| Empirical, 13:00-19:00 | 9.5 | 15.4 | 29.5 | 42.4 | 50.5 | 58.6 | 70.9 | 84.8 | 91.3 |

Two things are true at once. The centre is honest: the median is undercut 51.5% of the time over the whole test, 50.5% in the afternoon block, and between 50 and 54% in every zone. The tails are not: 9% of outcomes fall below the 5% quantile and 9% above the 95%, so the 90% band holds 82% of outcomes and the 50% band holds 42%. Both tails are too thin by about the same amount, in every year, every zone and every hour block.

**By year.** Coverage of the 90% band is 0.80 in 2022 and 2023, 0.83 in 2024 and 2025 and 0.84 in 2026, so the growing window helps, slowly. The model does widen when it should: the mean 90% band is $77 wide in 2022, $34 in 2023, $35 in 2024, $62 in 2025 and $58 in 2026. It widens by less than the market does.

**2023 is the dishonest year.** The median was undercut 65% of the time and the 25% quantile 41%: the whole distribution sat too high for a year. The reason is the regime. The model that predicted January 2023 was fitted on 2021 and 2022, and 2022 is the year Henry Hub averaged about $6.50; 2023 averaged about $2.50. The level features, yesterday's DA and its daily mean, carried most of the adjustment, which is why 2023 still beats every baseline by 18%, but the error distribution the quantile boosters had learned was 2022's. By 2024 the window had absorbed it and the median was back within half a point of 50%. A live model will meet this again at the next regime change, and the fix is not more history but a feature for the level of gas, which this panel lacks (section 1).

**By zone and hour.** The lower tail is thinnest in the lower Hudson zones: 10 to 11% of outcomes fall below the 5% quantile in DUNWOD, MILLWD, HUD VL and the city, against 7% in NORTH. In the 13:00-19:00 block the 90% band holds 79% in MILLWD and DUNWOD and 85% in NORTH.

**Verdict.** The median can be used as it is. The bands cannot: a trader reading the 5% and 95% quantiles as one-in-twenty events would be surprised nearly twice as often as promised. The honest reading of the 90% band is an 82% band. Version 2 should scale the outer quantiles by a factor fitted on the trailing months' own undercut rates, which is legal at the close because it uses only past residuals, and should put the gas level into the panel.

## 6. When the model is good and when it is not

![By hour of day](figures/W6-4-hour-of-day.png)

The plan asked for a model that is good from 13:00 to 19:00, the hours in which notes A and B found the money. By block, the pinball loss of the model and of DA lag 1, the skill, and the share of outcomes inside the 90% band:

| Block | Model | DA lag 1 | Skill | 90% coverage |
|---|---|---|---|---|
| Night 00-05 | 3.53 | 4.44 | 0.21 | 0.81 |
| Morning 06-12 | 5.58 | 6.95 | 0.20 | 0.82 |
| Afternoon 13-19 | 8.30 | 10.49 | 0.21 | 0.82 |
| Evening 20-23 | 5.33 | 6.86 | 0.22 | 0.84 |

The skill is flat across the day; the loss is not. Hours 17 and 18 cost $12.4 and $11.2 per level, three times the night, and the median misses by $32 and $30 there against $9 to $10 at 03:00. The hour with the least skill is 08:00 (0.16), the morning ramp, where yesterday's DA already knows most of what there is to know. The hours with the most are 05:00, 13:00, 15:00, 22:00 and 23:00, at 0.24 to 0.25.

In the afternoon block by zone:

| Zone | Model | DA lag 1 | Skill | Median MAE | 90% coverage |
|---|---|---|---|---|---|
| WEST | 6.75 | 8.65 | 0.22 | 18.3 | 0.83 |
| GENESE | 6.86 | 8.59 | 0.20 | 18.5 | 0.83 |
| CENTRL | 7.03 | 8.87 | 0.21 | 19.0 | 0.83 |
| NORTH | 7.70 | 9.39 | 0.18 | 20.8 | 0.85 |
| MHK VL | 7.24 | 9.15 | 0.21 | 19.6 | 0.82 |
| CAPITL | 8.91 | 11.75 | 0.24 | 24.0 | 0.82 |
| HUD VL | 8.13 | 10.40 | 0.22 | 21.8 | 0.80 |
| MILLWD | 8.63 | 10.97 | 0.21 | 23.0 | 0.79 |
| DUNWOD | 8.85 | 11.29 | 0.22 | 23.6 | 0.79 |
| N.Y.C. | 9.24 | 11.69 | 0.21 | 24.6 | 0.81 |
| LONGIL | 12.00 | 14.68 | 0.18 | 32.3 | 0.82 |

Long Island is the hardest zone at every hour and the one with the least skill; its afternoon median misses by $32. The Capital zone, the most volatile upstate, is where the model adds most.

![N.Y.C. on 1 July 2026](figures/W6-7-fan-2026-07-01.png)

**One day.** The fan chart is the city on 1 July 2026 as issued before 05:00 on 30 June. The median peaked at $131 and the 95% quantile at $637; the DA price, set six hours after the forecast, cleared at $323 at its peak; real time printed $1693 at 17:00 and $1382 at 18:00. The model knew the afternoon was dangerous, with a 95% quantile 5 times its median and a band that opened from 12:00, and the outcome still left the band. That is what an 82% band looks like on a spike day. It is also a warning for Week 7: the median alone, read against the DA, says sell virtual supply at $308 and expect $131; the upper tail says that one time in ten the loss is open-ended. The bid logic must price the whole distribution, not its centre.

## 7. What the model uses

![Feature importance](figures/W6-5-importance.png)

Gain share of the median booster, averaged over the 59 refits. Correlated features split gain between them, so the groups mean more than the ranks.

| Group | Share | Leading members |
|---|---|---|
| Yesterday's DA curve | 0.57 | `da_lag1` 0.46, daily mean 0.06, 7-day mean 0.02, daily max 0.02, energy component 0.01 |
| Overnight fuel mix on D-1 | 0.10 | nuclear 0.022, dual fuel 0.017, wind 0.017, gas 0.015, hydro 0.014, other renewables 0.014 |
| NYISO load forecast | 0.08 | system forecast 0.043, its change from the D-1 forecast 0.031 |
| Season and calendar | 0.06 | day-of-year sine and cosine 0.045, weekday 0.006, month 0.005 |
| Weather | 0.04 | Central Park temperature 0.022, day's max 0.008 |
| Yesterday's real-time morning | 0.04 | 00:00-04:00 RT mean 0.021, its gap to DA 0.015 |
| Trailing real-time level, D-2 system load | 0.03 | 28-day mean 0.012, D-2 system load 0.011, 7-day mean 0.006 |
| Yesterday's constraints | 0.03 | total shadow 0.014, Central East hours 0.005, Central East shadow 0.004 |
| Load lags and our own load forecast | 0.005 | own forecast 0.002, its gap to NYISO 0.002 |
| Zone | 0.004 | |
| Scheduled virtuals | 0.0002 | |

Four readings. First, the model is yesterday's DA curve, corrected. Nearly half the gain goes to the single feature `da_lag1` and the zone itself carries almost none: the zonal structure arrives through yesterday's price. Second, the overnight fuel mix is the outage and fuel-switch signal that works. Nuclear MW at 00:00-04:45 says which units are down; dual-fuel MW says whether the city's units burned oil overnight, which says gas was tight; wind MW says what the morning's supply stack looked like. Together they carry as much as the load forecast, and they stand in for the two feeds the panel lacks. Third, weather and our own load forecast add almost nothing once NYISO's forecast is in: the load forecast encodes the weather, and ours agrees with NYISO's too closely to be a second opinion (section 3). It earned its place as a check on NYISO's file, not as a feature. Fourth, the scheduled virtual position carries nothing at the median. Note B found the crowd's net position shifts the mean DART by about $4 between its extreme quintiles; against a median error of $16 that signal is real but small, and it may matter more to the tails than to the centre, which gain on the median booster does not measure.

## 8. What this note does not claim, and what comes next

**Not a trading result.** Pinball skill against yesterday's DA is not P&L. A virtual is settled on the difference between tomorrow's DA price, which clears at 11:00, six hours after these quantiles are issued, and the real-time price the quantiles describe. Whether the quantiles carry money is a question about their relation to a DA price they have not seen. That is Week 7's question, and the simulator answers it with $0.50/MWh of charges on every MWh.

**Not calibrated in the tails.** The 90% band is an 82% band (section 5). Nothing in Week 7 should size a position on the outer quantiles until version 2 corrects them.

**Not tuned.** The hyperparameters were set once before the first run and the same model predicts every zone and every hour. A tuned version may do better, and it must be tuned on a declared development window, 2022 to 2023, with 2024 to 2026 held out, so that the number reported for the held-out years is still out of sample.

**Weakest where a live desk would start.** The 2022 results, with one year of history and a regime the model had never seen, are what the first year of any live deployment would look like.

**Missing feeds.** The generation outage forecast began archiving on 30 November 2026 and the gas price needs an EIA key. The overnight fuel mix is the proxy for both and the model's second-largest input; the real feeds should replace it when they exist.

**Next.** Week 7 builds the bid logic on these quantiles: the probability that real time exceeds the DA by more than charges and a margin, by zone and hour, a position size from the band width, and a paper P&L from January 2022 to November 2026 against the crowd's P&L in note B. Version 2 of the model follows the simulator, not the other way round, because the simulator will say which part of the distribution the money depends on.
