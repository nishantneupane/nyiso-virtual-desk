# Week 4 note: Fundamentals and congestion

*What moves the spreads between New York's zones, 2021 to 2026.* Written 2026-12-01 from hourly zonal prices with components, 228,318 day-ahead and 1,021,845 real-time limiting-constraint rows, and 11,357,952 five-minute interface flow readings, January 2021 to 30 November 2026. Reproduce with `uv run desk research congestion --days 2026-07-01,2026-05-24,2026-10-16,2026-07-02,2026-06-12`; narrate any day with `uv run desk research day --day YYYY-MM-DD`.

## The claim

Every spread between two New York zones is congestion plus marginal losses, because the energy component is the same at every zone in every hour (the data agrees to the cent). The largest spread in the state, upstate to downstate, changed character in 2024. Central East, the interface that defined New York congestion for two decades, bound 6,283 day-ahead hours in 2021 and 329 in 2026 through November. The congestion share of the Zone G minus Zone A basis fell from 73 to 80 percent in 2021 to 2023 to about 30 percent since, and what is left of the basis is mostly marginal losses, which have grown fivefold at the western zones. The New York City premium over Zone G is small in the mean, $0.7 to $3.0/MWh day-ahead, and lives almost entirely in real time, in a few hours a year when a 345 kV or 138 kV facility inside the city binds. The three largest city premiums of 2026 and the three largest upstate discounts were all made by 138 kV and 345 kV facilities in Zones G, J and K hitting the $4,000 shortage price, with Central East at 58 to 85 percent of its enlarged limit. The one Central East day worth narrating in 2026 was a derated holiday Sunday in May, and it moved the WEST price, not the city's.

## 1. The decomposition

Mean congestion component by zone and year, day-ahead (USD/MWh):

| Zone | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| WEST | 3.6 | 5.2 | 0.9 | 0.2 | 0.0 | −2.0 |
| GENESE | 1.3 | 3.3 | 0.9 | 0.2 | 0.2 | −0.9 |
| CENTRL | 1.9 | 4.5 | 1.4 | 0.4 | 0.5 | 0.3 |
| NORTH | −3.9 | −4.0 | −0.7 | −0.7 | 0.5 | 0.1 |
| MHK VL | 1.6 | 4.7 | 1.4 | 0.5 | 1.0 | 0.2 |
| CAPITL | 15.0 | 38.1 | 9.8 | 2.8 | 6.5 | 0.7 |
| HUD VL | 10.7 | 25.3 | 6.4 | 1.8 | 3.1 | 1.2 |
| MILLWD | 11.3 | 25.9 | 6.6 | 2.1 | 3.5 | 1.5 |
| DUNWOD | 11.2 | 25.9 | 6.6 | 2.1 | 3.5 | 1.5 |
| N.Y.C. | 11.9 | 26.6 | 6.7 | 2.9 | 5.3 | 1.7 |
| LONGIL | 23.0 | 36.7 | 13.0 | 6.6 | 8.4 | 0.6 |

![Congestion components and the two spreads](figures/W4-1-congestion-components.png)

Three things stand out. The six downstate zones (CAPITL southward) moved together until 2023, which is what a single binding interface upstream of all of them produces. From 2024 the downstate congestion component fell by a factor of three to five while the real-time component stayed higher than day-ahead everywhere downstate (N.Y.C. 3.6 against 2.9 in 2024, 7.3 against 5.3 in 2025, 3.1 against 1.7 in 2026): the market under-prices in-city congestion day-ahead, consistently. And WEST and GENESE turned negative in 2026, which is generation trapped behind local constraints in the west, not an upstate-downstate story at all.

The loss component tells the other half. Mean day-ahead loss component, WEST: −0.2 in 2021, −1.4 in 2024, −3.4 in 2025, −4.4 in 2026. N.Y.C.: 3.0, 2.7, 3.9, 4.1. The Zone G minus Zone A spread in 2026 is $10.9 day-ahead, of which $3.2 is congestion and $7.7 is loss. In 2022 it was $25.1, of which $20.1 was congestion. The basis did not disappear when Central East stopped binding; it changed from a shadow price into a loss factor, which is a different thing to trade: losses move with the energy price and the flow pattern and never spike.

| Pair, year | DA spread | of which congestion | RT spread | of which congestion | RT 99th pct | RT max |
|---|---|---|---|---|---|---|
| HUD VL − WEST, 2021 | 9.7 | 7.1 | 9.2 | 6.5 | 77 | 684 |
| HUD VL − WEST, 2022 | 25.1 | 20.1 | 28.0 | 23.1 | 197 | 1,555 |
| HUD VL − WEST, 2023 | 7.6 | 5.5 | 7.5 | 5.7 | 67 | 312 |
| HUD VL − WEST, 2024 | 5.0 | 1.6 | 4.7 | 1.5 | 56 | 233 |
| HUD VL − WEST, 2025 | 9.5 | 3.1 | 10.2 | 4.5 | 94 | 800 |
| HUD VL − WEST, 2026 | 10.9 | 3.2 | 12.3 | 6.3 | 95 | 1,050 |
| N.Y.C. − HUD VL, 2021 | 1.8 | 1.2 | 2.4 | 1.9 | 34 | 344 |
| N.Y.C. − HUD VL, 2022 | 2.2 | 1.3 | 2.6 | 1.7 | 39 | 252 |
| N.Y.C. − HUD VL, 2023 | 0.7 | 0.3 | 1.5 | 1.2 | 24 | 1,160 |
| N.Y.C. − HUD VL, 2024 | 1.8 | 1.2 | 3.0 | 2.6 | 58 | 625 |
| N.Y.C. − HUD VL, 2025 | 3.0 | 2.1 | 5.2 | 4.5 | 79 | 2,629 |
| N.Y.C. − HUD VL, 2026 | 1.4 | 0.5 | 1.7 | 1.1 | 30 | 725 |

The city premium over Zone G is a real-time phenomenon: in every year the RT spread exceeds the DA spread, the day-ahead market prices in-city congestion at 40 to 70 percent of what materializes, and the 99th percentile hour is 20 to 50 times the mean. A paired virtual (sell day-ahead in the city, buy day-ahead in Zone G) wins 54 to 77 percent of hours and loses money every year, −$0.4 to −$2.1/MWh: the same median-versus-mean shape as note A, now in a spread.

## 2. What binds, and how that changed

The day-ahead limiting-constraint file names facilities, not interfaces. Grouped onto the corridors a trader talks about, facility-hours binding per year:

| Group | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|
| Central East | 6,283 | 5,675 | 4,495 | 894 | 1,042 | 329 |
| Dunwoodie-Sprain Brook 345 kV | 5,436 | 6,646 | 7,084 | 4,332 | 2,886 | 3,605 |
| New York City | 9,614 | 10,007 | 6,151 | 10,355 | 18,968 | 6,072 |
| Long Island | 7,131 | 3,441 | 4,625 | 4,925 | 6,834 | 4,571 |
| Lower Hudson Valley | 1,019 | 2,341 | 975 | 487 | 813 | 421 |
| External schedules | 6,726 | 7,836 | 3,416 | 5,054 | 6,667 | 6,031 |
| Upstate (everything else) | 10,365 | 8,960 | 5,876 | 5,591 | 5,663 | 8,615 |

![Binding facility-hours by group and month](figures/W4-2-binding-by-group-da.png)

The ten facilities that bound most often since 2021, day-ahead:

| Facility | Group | Hours | Mean shadow price | Hour-weighted total |
|---|---|---|---|---|
| CENTRAL EAST - VC | Central East | 18,706 | 41.7 | 780,625 |
| DUNWODIE 345 SHORE_RD 345 1 | Dunwoodie-Sprain Brook | 15,338 | 10.9 | 167,565 |
| SCH - NE - NY | External | 11,247 | 11.4 | 128,722 |
| FRESHKLS 138 WILLWBRK 138 1 | New York City | 11,195 | 10.1 | 113,260 |
| SCH - NPX_1385 | External | 10,505 | 13.2 | 138,985 |
| SPRNBRK 345 EGRDNCTR 345 1 | Dunwoodie-Sprain Brook | 8,607 | 6.8 | 58,509 |
| RAINEY 138 VERNON 138 1 | New York City | 8,542 | 3.9 | 32,956 |
| SCH - PJ - NY | External | 7,685 | 16.1 | 123,511 |
| GREENWD 138 VERNON 138 1 | New York City | 7,432 | 35.1 | 261,209 |
| E179THST 138 HELLGATE 138 1 | New York City | 6,066 | 5.2 | 31,340 |

Central East is still the single most expensive constraint of the period, with three times the hour-weighted shadow price of anything else, but 93 percent of those hours are 2021 to 2023. The AC Transmission projects explain the break: Segment B, NY Transco's 345 kV line from Knickerbocker (Schodack) to Pleasant Valley, was energized in June 2023, and Segment A, the Marcy-to-New Scotland rebuild known as Central East Energy Connect, was completed in December 2023. Central East bound 476 day-ahead hours in November 2023, 40 in December, and 894 in all of 2024. The flows file shows the mechanism: the posted Central East limit averaged 2,056 MW in 2021, 1,837 in 2022 and 1,741 in 2023, then 2,837 in 2024, 2,840 in 2025 and 2,886 in 2026, while the mean flow stayed between 1,330 and 1,790 MW throughout. The interface gained about 1,100 MW and the flow did not follow.

The second-ranked facility is not an upstate line. Dunwoodie-to-Shore Road is the Y49 345 kV cable from Westchester into Long Island, and together with Sprain Brook-to-East Garden City (Y50) it bound 24,000 hours: Long Island's import limit, which is why LONGIL carries the largest congestion component in every year until 2026. Inside the city, Fresh Kills-Willowbrook (Staten Island), Greenwood-Vernon and Rainey-Vernon (the Queens-Brooklyn 138 kV ring) and East 179th-Hell Gate (Bronx) are the facilities that make the N.Y.C. premium. None of these is an interface a virtual trader can see in the flows file; all of them are visible the day before in the day-ahead constraint file.

The external schedules are the third story. The New England export schedule bound 11,247 hours and the PJM import 7,685: the interties are at their limits far more often than any internal interface in 2024 to 2026, which matters because an intertie constraint moves the whole-state price, not a zonal spread.

## 3. Interfaces against their limits

![Central East: binding hours, hours near the limit, the limit, and the basis](figures/W4-3-central-east.png)

Hourly mean flow against the posted limit, 2021 to 2026:

| Interface | Mean posted limit (MW) | Mean flow (MW) | Hours at ≥ 95% of limit, by year |
|---|---|---|---|
| Central East | 2,056 → 2,886 | 1,330 to 1,790 | 1,263 / 640 / 74 / 192 / 260 / 107 |
| Dunwoodie South | 4,480 to 4,600 | 1,600 to 2,190 | 0 / 0 / 0 / 0 / 0 / 2 |
| UPNY-ConEd | 5,470 to 6,420 | 2,815 to 3,350 | 1 / 18 / 0 / 0 / 0 / 0 |
| Total East | 6,190 to 7,550 | 3,005 to 3,680 | 0 / 1 / 0 / 0 / 0 / 0 |
| PJM-NY schedule | 2,050 to 2,250 | 478 → 1,173 | 0 in every year |

Three lessons for anyone who wants to build a flow-based model from this file.

First, Central East by three measures: day-ahead constraint hours 6,283 / 5,675 / 4,495 / 894 / 1,042 / 329; real-time constraint hours 3,022 / 3,178 / 1,857 / 174 / 247 / 117; hours with flow at 95 percent or more of the posted limit 1,263 / 640 / 74 / 192 / 260 / 107. The three agree on the shape and disagree on 2023, when the constraint bound 1,857 real-time hours while the flow averaged 76 percent of the posted limit. The posted limit and the limit the dispatch enforces are not the same number, and the constraint file is the one that prices.

Second, Dunwoodie South the interface almost never binds. Its posted limit is about 4,500 MW and the flow reached 95 percent of it in exactly two hours in six years, both on 1 July 2026. The interface name appears in the real-time constraint file for 14 hours in total. What binds, thousands of hours a year, are the facilities that make it up: Dunwoodie-to-Shore Road (4,998 real-time hours), Dunwoodie-to-Mott Haven, Sprain Brook-to-West 49th Street. When a trader says "Dunwoodie South bound," the file says Y49 bound.

Third, the external schedules bind on paper, not in the flows. The PJM-NY schedule constraint appears in 7,685 day-ahead hours while the posted PJM-NY limit is never approached; the mean import rose from 478 MW in 2022 to 1,173 MW in 2026 against a limit of about 2,100. The limit the schedule hits is a scheduling limit the flows file does not describe.

CHPE, for the record, because note C will need it: the posted limit was zero through March 2026, the line delivered a mean of 96 MW in May with 21 hours at 1,250 MW, the July posted limit averaged 447 MW (the cable fault), and the line ran at a mean of 315 MW in August, 385 in September, 223 in October and 630 in November, with 176 November hours at the full 1,250 MW. Its first winter starts with 630 MW of in-city supply that did not exist a year ago.

## 4. The basis as a trade: Central East in DA, in RT, or both

A paired virtual, selling day-ahead in Zone G and buying day-ahead in Zone A, settles on the DA-to-RT change in the G minus A spread. Conditioning on whether Central East bound in the day-ahead file and whether it bound in at least six of the hour's twelve real-time intervals:

| Period | DA bound | RT bound | Share of hours | Spread DA | Spread RT | Paired P&L per MWh | Hit rate |
|---|---|---|---|---|---|---|---|
| 2021 to 2023 | no | no | 36% | 5.5 | 6.7 | −1.2 | 54% |
| | no | yes | 1% | 17.0 | 43.1 | −26.1 | 15% |
| | yes | no | 32% | 14.2 | 7.7 | +6.5 | 87% |
| | yes | yes | 31% | 24.1 | 31.1 | −6.9 | 40% |
| 2024 to 2026 | no | no | 91% | 6.6 | 7.5 | −0.9 | 57% |
| | no | yes | 0.5% | 12.1 | 41.9 | −29.7 | 4% |
| | yes | no | 7% | 23.7 | 16.3 | +7.5 | 81% |
| | yes | yes | 2% | 38.4 | 49.2 | −10.7 | 31% |

Read across a row and the shape is the same in both regimes. When the day-ahead market schedules Central East as binding and real time does not confirm it, the day-ahead spread overshoots by $6.5 to $7.5/MWh and the paired position wins more than four hours in five. When real time confirms, the day-ahead spread undershoots by $7 to $11. Day-ahead binding on its own is therefore worth nothing: in 2021 to 2023 the two states split 32 to 31 and net to about zero. What is worth something is the conditional: given that Central East is scheduled to bind, will it bind in real time? Since 2024 the question comes up 9 percent of the time instead of 63 percent, and the answer is "no" in four hours out of five. The base rate moved. That is the Phase 2 congestion-desk model in one sentence, and it is also why the day-ahead constraint file, which is public at 11:00 the day before, is a feature the Week 6 models should carry.

## 5. The largest spreads of 2026, explained with what bound

Ranked by the realized (real-time) daily mean spread. The day-ahead market's expectation for the same day is in the second column.

| | Day | RT spread | DA spread | Largest hour |
|---|---|---|---|---|
| N.Y.C. over HUD VL | 1 July | +75.9 | +3.0 | +382.6 at 17:00 |
| | 16 October | +30.7 | +8.1 | +724.9 at 18:00 |
| | 12 June | +28.7 | +2.5 | +476.9 at 23:00 |
| WEST under HUD VL | 2 July | −148.5 | −51.6 | −1,049.7 at 13:00 |
| | 1 July | −136.8 | −12.1 | −1,049.6 at 17:00 |
| | 3 July | −89.9 | −81.3 | −753.9 at 18:00 |

**1 July, the first day of the heat wave.** Load peaked at 29,541 MW and the pre-close forecast missed it by at most 375 MW; this was not a forecast story. At 11:00, with load at 23.6 GW, the posted Dunwoodie South limit was cut from 4,350 to 3,925 MW and then to 3,530 MW for the afternoon, the flow sat at 94 to 97 percent of it, the interface itself entered the real-time constraint file at $600, and Mott Haven-to-Dunwoodie bound alongside it: the city printed $401 against $72 in Zone G. From 14:00 the whole southeast went: Fox Hills-to-Greenwood (the Staten Island feed into Brooklyn, both circuits), Newbridge-to-Stewart Avenue on Long Island, Chester-to-Shoemaker in Orange County and Van Wagner-to-Leeds between the Capital and Hudson Valley zones all hit the $4,000 shortage price. At 17:00 New York City settled at $1,693, Zone G at $1,310, WEST at $261. The city's real-time congestion component was $1,400. Day-ahead had priced the city premium at $10 and the upstate basis at $37; real time delivered $383 and $1,050. Central East flowed 1,854 MW against a limit of 3,220.

**2 July, the year's peak.** Load reached 31,073 MW, 1,010 MW above the pre-close forecast in the worst hour. At 13:00 Zone G printed $1,104 and WEST $54: Van Wagner-to-Leeds bound at $4,000 in every interval of the hour under the Athens-to-Van Wagner contingency, Chester-to-Shoemaker at $4,000 under the Ramapo contingency, Newbridge-to-Stewart at $4,000. Central East flowed 2,017 MW against 3,228. CHPE came on at 13:00 and ran at its full 1,250 MW from 15:00. The day-ahead market had seen the Orange County constraint (Chester-to-Shoemaker bound 5 day-ahead hours at a mean shadow price of $3,825) and priced the 14:00 to 18:00 basis at $171 to $226; real time delivered $222 to $362 in those hours and $1,050 in an hour day-ahead had priced at $18.

**3 July.** The day-ahead market priced the basis fully this time, $256 to $348 for 15:00 to 17:00 with Chester-to-Shoemaker bound 11 day-ahead hours at $2,771, and real time came in below it at $145 to $240: the paired upstate-downstate virtual would have made over $100/MWh in those three hours and given most of it back at 18:00, when real time printed $754 against a day-ahead $244. Central East reached 2,870 MW against 3,385, 85 percent, the closest it came to binding all summer. CHPE ran at 1,250 MW all day.

**16 October, one hour.** A mild Friday, 18.1 GW peak, under-forecast by 514 MW on average, nothing in the prices until 18:00, when the city printed $974, Zone G $249 and WEST $28, and at 19:00 everything was back at $40. In that hour Mott Haven-to-Dunwoodie bound at $4,000 under a contingency, Buchanan North 345/138 kV at $4,000, Lake Success-to-Shore Road at $4,000 in all twelve intervals, Chester-to-Shoemaker at $4,000. The day-ahead market knew the configuration: Buchanan North bound 16 day-ahead hours at a mean of $132 and the day-ahead city premium for 18:00 was $20, the highest of the day. It knew where, not how much. The posted Central East limit that day was 2,440 to 2,633 MW, an outage-season derate, and Central East itself bound briefly at 17:30 and 19:00. This is the Dunwoodie South story at the facility level: one circuit, one contingency, one hour, $725/MWh.

**12 June.** A warm Friday, 27.2 GW, under-forecast by 980 MW in the worst hour. At 17:00 WEST printed −$23 while the city printed $476 and Zone G $362: Chester-to-Shoemaker at $4,000 in every interval, Van Wagner-to-Leeds at $3,460. Then at 23:00, with load falling through 21 GW, the city printed $532 against $55 in Zone G: the Dunwoodie South interface itself hit $4,000 for a single five-minute interval, with the Goethals-to-Linden tie to PJM at $600. One interval in twelve made a $477 hourly spread, and the hourly-integrated real-time price a virtual settles against includes it.

The pattern across the six days: the 2026 upstate discount is a Zone G story, made by Chester-to-Shoemaker under its Ramapo contingencies and by the Leeds-to-Van Wagner path between Zones F and G, with Central East at 58 to 85 percent of its enlarged limit on every one of them. The city premium is made by in-city 138 kV (Fox Hills-to-Greenwood) and by the Dunwoodie South facilities under contingency, and it lives in single hours and sometimes single intervals.

## 6. Two days narrated end to end

![24 May 2026: a Central East day](figures/W4-day-2026-05-24.png)

**A Central East binding day: Sunday 24 May 2026.** The Sunday of Memorial Day weekend, load between 12.3 and 15.5 GW, under-forecast by 428 MW on average. The posted Central East limit was cut to 2,137 to 2,300 MW for the day (a maintenance derate against a normal 2,900) and the flow sat on it from midnight to midnight, 2,000 to 2,230 MW. Central East bound 20.8 real-time hours at a mean shadow price of $39 and a maximum of $113, and 17 day-ahead hours at $15. Upstream of the interface WEST printed −$11 at 01:00 and stayed below $13 until 11:00; downstream Zone G held at $30 to $37. The real-time basis was $45 at midnight and $27 to $37 through the night; the day-ahead market had priced it at $13 to $22. The Meyer 230 kV transformer in Genesee bound 16 day-ahead hours as well, so the west was trapped twice, locally and at the interface. The city premium over Zone G was $0.1 to $0.4 in every hour. That is what Central East does when it binds now: it moves the WEST price, in the overnight hours, on a low-load day with a derate, and it leaves the city alone.

For scale, the strongest Central East day in the data is Christmas Day 2022, during Winter Storm Elliott: the posted limit was about 2,000 MW, the flow sat at 1,880 to 1,926 MW all day, the constraint bound all 24 real-time hours at a mean shadow price of $433 and a peak of $1,276, Zone G printed $150 to $418 against $27 to $89 in WEST, and load ran 911 MW above the pre-close forecast on average and 1,680 MW above it at worst. Reproduce it with `uv run desk research day --day 2022-12-25`. Nothing like it has been possible since the limit went to 2,900.

![1 July 2026: a Dunwoodie South day](figures/W4-day-2026-07-01.png)

**A Dunwoodie South binding day: Wednesday 1 July 2026.** Narrated in Section 5. The elements, in order: a posted Dunwoodie South derate from 4,350 to 3,530 MW announced into a 29.5 GW day; the flow at 94 to 97 percent of the derated limit from 11:00 to 13:00 with the interface itself in the constraint file at $600; the in-city Fox Hills-to-Greenwood circuits at $4,000 from 14:00; a $1,693 city price at 17:00 with a $1,400 congestion component; Central East at 58 percent. The day-ahead constraint file for 1 July listed East 13th Street-to-Farragut and Fox Hills-to-Greenwood binding 14 hours each at $140 and $83. The market knew the city would be constrained and priced it at $10.

## 7. What this note does not claim, and what comes next

The facility-to-corridor grouping is hand-made from substation names. Chester-to-Shoemaker sits in the "Lower Hudson Valley" bucket but prices Zone G, and a dozen 115 kV lines upstate are lumped together. The grouping is a reading aid; the facility table is the evidence.

The posted interface limit in the flows file is not the limit the dispatch enforces (Section 3, Central East in 2023), so a flow-over-limit model built from that file alone would miss most binding hours. The constraint files are the ground truth for "did it bind"; the flows file is the ground truth for "how loaded was it."

Why the loss component grew fivefold at WEST is a hypothesis, not a finding: more west-to-east flow after the AC Transmission projects and more upstate renewables would do it, and so would a change in how NYISO computes marginal loss factors. It matters because losses are now most of the upstate-downstate basis in day-ahead.

The store had no pre-close load-forecast vintage for 6 October to 1 November 2026 when the 16 October narrative was first run: the October chunk of the backfill had failed partway and the resume check only looked at the month's last day. The month was re-pulled, the check now requires every day of a month to be present, and no operating day since 2 January 2021 lacks a pre-close vintage.

Next: Week 5, the virtual market from the outside (note B). For the Phase 2 congestion desk, the model to build is the one Section 4 names: the probability that a day-ahead Central East schedule binds in real time, and its 2026 equivalents on the Leeds-to-Van Wagner path and the Orange County 138 kV. For note C, CHPE's first winter starts from a November baseline of 630 MW and 176 hours at full output.
