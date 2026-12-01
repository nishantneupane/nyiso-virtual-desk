# Data access findings and a first look at November 2026

Date: 2026-11-30. Scope: what market data a self-directed power-trading project can actually get, what the first month of NYISO data says, and what that does to the project's hypotheses. One month of data; nothing here is a conclusion.

## 1. Data access: three markets, three very different answers

| Market | Account needed | What is open | What is not | Verdict |
|---|---|---|---|---|
| PJM | PJM Tools account approved by a Company Account Manager, then a Data Miner 2 key | Nothing programmatic without the key | Everything | Could not obtain the key; abandoned |
| ERCOT | None for the public report listing and the annual archives; a self-service Public API registration for history of forecasts | Annual DA and RT hub and load-zone price files (131,400 DA rows and 805,920 RT rows for 2025 pulled in under a minute), today's DAM and RT prices, ancillary prices, load forecast, and the 60-day DAM disclosure with QSE names, energy-only offers, awards and point-to-point bids (pulled for 20 Sep 2026) | The public listing holds only a rolling window, so forecast vintages (load, wind, solar) have no history without the API | Strong option B; depends on one instant registration |
| NYISO | None | Full history: DA and RT prices at all 11 zones and every generator bus, the daily load forecast as issued (vintages back to at least 2023), behind-the-meter solar forecast with publish time, actual zonal load, fuel mix, 5-minute interface flows and limits, DA and RT limiting constraints, DA ancillary prices, capacity prices | Generation outage forecast is served as "latest" only; masked bid data lag unverified | Chosen. Zero gatekeeping |

Weather (Open-Meteo) needs no key and serves archived forecasts as "previous day N" values, which is the vintage a day-ahead trader had. EIA's Henry Hub needs a free key issued instantly and is optional.

## 2. Engineering findings from the first pulls

- **The information cutoff drives everything.** NYISO bids are due at 05:00 ET on the day before. With a six-hour model latency assumption, the lead-1 weather run never qualifies for any hour of the operating day; the point-in-time query falls back to lead 2 automatically. The load forecast that qualifies is the file NYISO issued at about 07:00 two days before the operating day, not the one from the previous morning.
- **The leakage audit passes on real data.** For operating day 20 Nov 2026 the information set held 2,016 feature rows, the latest-published of which was stamped exactly at the 05:00 cutoff; the 264 outcome rows were kept apart.
- **DST is handled consistently across NYISO's files.** Every full year from 2021 to 2025 yields exactly 8,760 hours (8,784 in 2024) in both the day-ahead and the real-time hourly files, so the 23- and 25-hour days line up. An earlier two-hour gap in November turned out to be the last two hours of the day not yet posted at pull time, not a DST artifact.
- **Feeds without history must be archived from day one.** NYISO's generation outage forecast is served only as the latest vintage. (PJM's wind and solar forecasts were the same, with a 30-day window.) The desk archives it on every run.
- **Two bugs found by the first live backfill, both fixed:** a single-row fetch that left a DuckDB result open and blocked the next statement, and a "month already present" check that skipped a month after a two-day smoke pull. Months now count as complete only when stored rows reach the month's last day.

## 3. First look: NYISO, 1 to 30 November 2026

All prices $/MWh, hourly DA against hourly-integrated RT, no charges applied.

**Day-ahead minus real-time by zone**

| Zone | Mean DART | Median DART | Share of hours DA > RT | Std dev | RT max | DART min |
|---|---|---|---|---|---|---|
| LONGIL | -0.29 | +0.48 | 54% | 18.9 | 320 | -277 |
| N.Y.C. | -1.01 | +0.24 | 52% | 16.5 | 325 | -283 |
| MILLWD | -1.18 | +0.22 | 51% | 16.3 | 323 | -281 |
| DUNWOD | -1.20 | +0.20 | 51% | 16.4 | 323 | -281 |
| HUD VL | -1.30 | +0.07 | 50% | 16.3 | 322 | -280 |
| CAPITL | -1.42 | -0.06 | 50% | 16.1 | 319 | -278 |
| WEST | -1.28 | -0.11 | 49% | 14.9 | 291 | -254 |
| NORTH | -1.69 | -0.26 | 47% | 15.6 | 309 | -270 |

Reading: in every zone the mean DART is negative (real time ran above day-ahead) while the median is near zero or positive downstate. Day-ahead beat real time in about half the hours and lost the month on a handful of spikes. That is the right-skewed real-time distribution the plan expects, and it means a naive "sell day-ahead every hour" desk would have been down in November despite winning more hours than it lost.

**Peak against off-peak, N.Y.C. and WEST**

| Zone | Block | Mean DART | Share DA > RT |
|---|---|---|---|
| N.Y.C. | peak 07-22 | -1.44 | 56% |
| N.Y.C. | off-peak | -0.15 | 43% |
| WEST | peak 07-22 | -1.81 | 53% |
| WEST | off-peak | -0.21 | 40% |

Reading: the peak block is where DA wins more often and loses more money. The off-peak block is close to flat and DA wins less than half the time.

**Where the money went**

| Hour (ET) | N.Y.C. RT | N.Y.C. DA |
|---|---|---|
| 20 Nov 08:00 | 324.55 | 42.02 |
| 16 Nov 07:00 | 164.77 | 78.97 |
| 17 Nov 16:00 | 154.31 | 54.33 |
| 20 Nov 07:00 | 149.41 | 66.02 |
| 18 Nov 08:00 | 141.43 | 47.04 |

Four of the five worst hours for a short-RT position were morning ramps in the week of 16 to 20 November. Cause not yet established; it is the first case study for research note A.

**Congestion was quiet.** Zone J cleared only $0.50 above HUD VL in day-ahead and $0.21 in real time on average; day-ahead congestion appeared in N.Y.C. in 2% of hours. The most frequent day-ahead binding facilities were a Long Island 138 kV line (257 hours), the New England scheduling interface (207), an Astoria to East 13th Street 345 kV path in the city (161), a western 115 kV line (119) and the PJM scheduling interface (77). November is a shoulder month; this says nothing yet about CHPE.

**NYISO's own load forecast, as a pre-close trader had it**

| Hours | Mean load (MW) | Bias (MW) | MAE (MW) | MAPE | Worst miss (MW) |
|---|---|---|---|---|---|
| 693 | 15,463 | -373 | 389 | 2.5% | 1,670 |

Reading: the vintage available before the 05:00 close under-forecast system load by 373 MW on average, about 2.4% of load, and the mean absolute error was almost entirely that bias. A consistent under-forecast is a feature, not noise.

**Does the forecast miss predict the spread?** In N.Y.C. the correlation between (forecast minus actual) and (DA minus RT) was +0.18 over 693 hours. In hours where the pre-close forecast under-shot actual load by more than 500 MW, DART averaged -4.34: real time ran above day-ahead by more than four dollars. There were no hours of a 500 MW over-forecast in November, so the other side is untested.

## 4. What this does to the hypotheses

- **Hypothesis 1 (load forecast error) is alive.** A standing under-forecast bias in the pre-close vintage, and a positive relationship between the miss and the spread, is exactly what a virtual-load bid would exploit. Needs years, not a month, and a model of the miss from weather.
- **Hypothesis 3 (the two-sided tail) is alive.** DA wins most hours and loses the month to a few morning ramps. Position sizing has to be built around that, not around the hit rate.
- **Hypothesis 4 (congestion basis) cannot be assessed in a shoulder month.** Wait for winter and for the backfill.
- **Research note C (CHPE) needs the 2025 to 2026 backfill before anything can be said.**

## 5. Next steps

1. Research note A on the day-ahead premium by zone, with the 16 to 20 November ramp as the opening case.

## 6. Backfill results (added the same evening)

The January 2021 to November 2026 backfill of every hourly NYISO feed took 38 minutes with no account and no failures. Coverage by year:

| Table | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (to 30 Nov) |
|---|---|---|---|---|---|---|
| DA zonal prices (hours × 11 zones) | 96,360 | 96,360 | 96,360 | 96,624 | 96,360 | 88,176 |
| RT hourly zonal prices | 96,360 | 96,360 | 96,360 | 96,624 | 96,360 | 88,154 |
| Load forecast vintages (publish days) | 361 | 364 | 362 | 364 | 363 | 300 |
| BTM solar forecast rows | 104,544 | 104,256 | 104,256 | 104,832 | 104,544 | 86,688 |
| Actual zonal load (hourly) | 103,104 | 105,120 | 105,120 | 105,408 | 105,120 | 96,156 |
| DA limiting constraints | 46,574 | 44,906 | 32,622 | 31,638 | 42,873 | 29,644 |
| DA ancillary prices | 385,440 | 385,440 | 385,440 | 386,496 | 385,440 | 351,648 |
| Fuel mix (5-minute) | 749,392 | 756,308 | 750,645 | 751,107 | 751,331 | 685,286 |
| Weather actuals | 438,000 | 438,000 | 438,000 | 439,200 | 438,000 | 393,350 |

Every full year carries exactly 8,760 hours in both price files (8,784 in 2024), so day-ahead and real-time align hour for hour including the DST days.

**The leakage audit passed on all 2,157 operating days** from 3 January 2021 to 29 November 2026. No day lacked outcomes; feature rows per day ranged from 782 to 2,028 with a median of 1,056.

**One data limit surfaced.** Open-Meteo's archived forecasts ("previous runs") hold only temperature before 19 January 2024; dew point, wind speed, cloud cover and shortwave radiation vintages begin on that date. The archived-forecast weather features are therefore complete for roughly 23 months and temperature-only for the three years before. Models that lean on the non-temperature weather vintages must be trained on 2024 onward, or the earlier years must use temperature plus calendar features only. Weather actuals (ERA5) are complete for the whole period.

Not pulled yet: the 5-minute real-time prices, interface flows and real-time constraints (`desk backfill --rt5`), which are only needed for the settlement check and the congestion module.
