# Research note C: CHPE's first year

*What 1,250 MW into Zone J did and did not do. The line's own record from NYISO's public flows file; Zone J's prices, congestion components and spreads for the twelve months before May 2026 and every month since; the interfaces and constraints around the city; the market's virtual positions; with the idle June and the July cable fault isolated. Written 2026-12-03 from data through 2026-11-30. Reproduce with `desk research chpe`; every table is a CSV under `notes/figures/C-*.csv`.*

## The claim

In its first seven months the Champlain Hudson Power Express delivered 1.33 TWh into Zone J: a 21% capacity factor, about a fifth of the pace of its 10.4 TWh-a-year contract. It was scheduled like a peaker, 58% of its energy in the seven hours from 15:00 to 21:00 and nine overnight hours in ten at zero. It sat available and almost unused through June, went out for eighteen and a half days in July after a cable fault, and ran at full output for three straight days for the first time at the end of November.

Against that record, Zone J did not get cheaper relative to its neighbours. The real-time congestion component in the city averaged $4.28 per MWh in May to November 2026, against $3.60 in the same months of 2025 and $2.46 in the twelve months before the line. The city's premium over Zone G fell from $3.26 to $1.99, and all of the fall is July 2025's heat. The basis over Zone A widened from $8.18 to $11.14. At the same city load, the congestion component was higher after the line in every load bin but the top one, where it was unchanged, and the day-ahead market priced more city congestion after the line than before, not less.

What the line did do shows in the constraints and in the hours it ran. The 138 kV constraint at its landing point, which bound 3,246 day-ahead hours in the seven months of 2025, bound six. The city's 138 kV constraints as a group bound a third as often day-ahead. The paths into the city from the north carried 100 to 260 MW less. And in the hours the line was at full output in ordinary load, the city's real-time premium over Zone G was twenty to thirty cents, against $1.20 to $4.40 when it sat idle at the same load. The congestion dollars did not fall because they were never in those constraints: in both summers they were in a few hot afternoons priced at Chester to Shoemaker and the Leeds lines in the Hudson Valley, upstream of Astoria, where 1,250 MW inside the city does nothing. Week 8's finding stands, CHPE does not show in Zone J's P&L, and this note says why.

## 1. The line as the market saw it

NYISO's five-minute flows file carries the line as the scheduled interface `SCH - HQ_CHPE` from 10 February 2026. The posted import limit was zero through 27 April; test flows of up to 750 MW ran on 28 to 30 April; the first hour at 1,250 MW was 1 May. NYSERDA's Tier 4 page gives commercial operation as 13 May 2026, and the state marked completion on 16 June. This note dates the regime from the first full hour, 1 May, the same date Week 8 used, and everything "after" below is 1 May to 30 November 2026, 5,137 hours.

| month | GWh | capacity factor | hours at 1,250 MW | hours at zero | hours with limit zero | mean posted limit |
|---|---|---|---|---|---|---|
| May 2026 | 72 | 7.7% | 17 | 658 | 168 | 960 |
| June | 58 | 6.5% | 0 | 642 | 0 | 1,250 |
| July | 67 | 7.2% | 43 | 672 | 475 | 447 |
| August | 235 | 25.2% | 132 | 476 | 4 | 1,240 |
| September | 277 | 30.8% | 163 | 398 | 46 | 1,167 |
| October | 166 | 17.8% | 82 | 525 | 112 | 1,060 |
| November | 454 | 50.4% | 173 | 195 | 0 | 1,245 |
| May to November | 1,328 | 20.7% | 610 | 3,566 | 805 | |

The contract NYSERDA signed is for Tier 4 RECs on energy delivered into Zone J, with a fact-sheet expectation of 10.4 TWh a year. Pro rata for 5,137 hours that is 6.1 TWh; the line delivered 1.33, 22% of the pace. Three months, May to July, delivered less than 75 GWh each, with the limit posted at 1,250 MW for every hour of June and the flow above 10 MW in 78 of June's 720 hours. The ramp came in August, and November, the first month the line looked like a transmission line, still left it idle 195 hours of 721, with the schedule topping out at 1,060 to 1,070 MW on most days from 9 to 24 November while the posted limit stayed at 1,250.

**It is scheduled like a peaker.** Hydro-Québec chooses the schedule, and the hour-of-day profile over May to November is the shape of a unit that sells into the evening: 67 to 98 MW on average in the six hours after midnight, with 86 to 93% of those hours at zero, rising through the afternoon to 663 MW at 18:00 and 659 MW at 19:00, when the line was at full output in 41% of days. The seven hours from 15:00 to 21:00 carried 58% of the energy. A desk that wants to know whether the line is there for the operating day's evening block can take the posted limit from the flows file; it cannot take the schedule, which is Hydro-Québec's day-ahead decision and is not in the public file.

**Outages, from the posted limit.** Runs of a day or more with the limit at zero after the first full hour, found by `outage_windows`:

| posted limit zero from | to | days |
|---|---|---|
| 4 May 19:00 | 7 May 19:00 | 3.0 |
| 9 May 23:00 | 11 May 15:00 | 1.7 |
| 28 May 15:00 | 30 May 18:00 | 2.1 |
| 4 July 09:00 | 23 July 01:00 | 18.7 |
| 15 September 10:00 | 16 September 17:00 | 1.3 |
| 12 October 00:00 | 16 October 16:00 | 4.7 |

The three May windows are commissioning. The July window is the cable fault the press covered: the line tripped on 1 July, the first day of the heat, returned on the morning of 2 July, the year's peak day, ran at 1,250 MW for ten hours that day and all of 3 July, and tripped again on the morning of 4 July; Hydro-Québec traced the second fault to a section of buried cable on the New York side and had the line out for the rest of the month. The posted limit came back at 01:00 on 23 July, the first schedules above 50 MW came on 25 July, the first hour above 1,200 MW on 27 July, and regular full-output hours from August, the month the press gave for the return to service. The September and October windows are not explained in anything found for this note.

**Hydro-Québec's round trip.** NYISO's flows file is positive into New York on every scheduled interface; its transfer-limit postings label the forward direction of `SCH - HQ - NY` as import. On that convention the existing tie at Chateauguay has been negative, New York exporting to Québec, in every month of the data: a mean of −530 MW in May to November 2025 and −575 MW in the same months of 2026. CHPE added +259 MW on average. Hydro-Québec's net position with New York went from 2.72 TWh of imports from New York in the seven months of 2025 to 1.62 TWh in 2026. The export at Chateauguay grew by 45 MW on average, 0.23 TWh over the seven months, so about a sixth of what the new line brought into the city went back out upstate. By hour of day the two together are positive into New York only from 17:00 to 20:00, +149, +279, +255 and +84 MW, and −530 to −560 MW through the night. Whatever the line is for the climate accounts, for the New York dispatch in its first seven months it was an evening import laid over a larger overnight export, which is why its effect, where there is one, should be looked for in the 15:00 to 21:00 block and nowhere else.

![](figures/C1-chpe-flow-limit-round-trip.png)

## 2. Zone J before and after

Zonal LBMP is energy plus congestion plus loss, energy is the same at every zone within an hour, and gridstatus already flips NYISO's congestion sign so that an import-constrained city carries a positive component. Zone J minus Zone G (N.Y.C. minus HUD VL) is the city's own premium: the Dunwoodie South and UPNY-ConEd paths and the in-city 345 and 138 kV network. Zone J minus Zone A (N.Y.C. minus WEST) is the whole upstate-downstate basis, Central East and the Hudson Valley included. A paired virtual, supply in the city and load in the other zone, earns the DA spread less the RT spread.

| window | hours | CHPE MW | city load MW | congestion DA | congestion RT | J − G DA | J − G RT | J − A DA | J − A RT | DART in J |
|---|---|---|---|---|---|---|---|---|---|---|
| twelve months before, May 2025 - Apr 2026 | 8,760 | | 5,790 | $1.10 | $2.46 | $1.21 | $2.40 | $10.71 | $12.81 | +$2.43 |
| same months before, May - Nov 2025 | 5,137 | | 5,879 | $1.15 | $3.60 | $1.28 | $3.26 | $5.66 | $8.18 | −$2.41 |
| after, May - Nov 2026 | 5,135 | 258 | 5,942 | $2.12 | $4.28 | $1.50 | $1.99 | $9.24 | $11.14 | −$0.67 |
| after, without the outage of 4 - 22 July | 4,687 | 283 | 5,835 | $1.51 | $4.28 | $1.39 | $1.98 | $8.47 | $10.85 | −$2.02 |
| the outage, 4 - 22 July 2026 | 448 | 0 | 7,060 | $8.45 | $4.26 | $2.74 | $2.11 | $17.30 | $14.22 | +$13.37 |
| the same days of 2025 | 448 | | 7,503 | $1.43 | $1.34 | $1.62 | $1.05 | $6.83 | $5.21 | +$5.16 |
| after, line at full output | 608 | 1,245 | 6,517 | $4.46 | $7.16 | $1.82 | $1.09 | $12.25 | $14.37 | +$1.28 |
| after, limit posted and line idle | 2,922 | 2 | 5,726 | $0.86 | $2.15 | $1.30 | $1.86 | $7.65 | $8.53 | −$0.79 |

All figures are means in $/MWh; "congestion" is Zone J's own component. The medians of J − G in real time are $0.48 before and $0.44 after.

**The congestion component rose.** $3.60 to $4.28 in real time on the same months, $1.15 to $2.12 day-ahead, and the day-ahead rise survives taking the outage out ($1.51). The month-by-month series (`C-zone-j-monthly.csv`, figure C2) says where: May 2026 printed $4.78 of real-time congestion against $0.83 in May 2025, June $4.51 against $6.45, July $15.84 against $15.12, August $1.26 against $0.55, September $0.24 against $1.05, October $3.20 against $0.61, November −$0.14 against $0.52. Three of the seven months were calmer than the year before and four were not. Hours with the component above $20 went from 91 to 196.

**The city premium fell, and July 2025 is the whole fall.** J − G in real time averaged $15.10 in July 2025, the month of the 2025 heat, and $4.98 in July 2026. Take both Julys out and the premium was $1.25 in the six remaining months of 2025 and $1.48 in those of 2026. The day-ahead market's premium for the city went up, $1.28 to $1.50; whatever the day-ahead market thought the line would do to the city, it did not price it as a lower premium.

**The basis widened, from the upstate half.** J − A in real time went from $8.18 to $11.14 and was higher in six of the seven months. Since J − G fell, the G − A part, Central East and the Hudson Valley, went from $4.92 to $9.15. Central East flowed 300 MW more on average in 2026 than in the same months of 2025 (1,660 against 1,358 MW) and reached 95% of its limit in 81 hours against 13, 67 of them in May 2026 alone. The money in the upstate-downstate pair moved further from the city, not nearer.

**DART in Zone J.** The city's day-ahead price was $2.41 under real time in the seven months of 2025 and $0.67 under in 2026, $2.02 under without the outage window. The improvement Week 8 saw in Zone J's ladder P&L, −$1.29 to +$0.59 per MWh, is this: a milder summer and the outage window's day-ahead premium, not a change in how the city clears.

![](figures/C2-zone-j-monthly.png)

## 3. At the same load

Seven months against seven months compares two summers. The fair cut this data allows is the same city load, in 1,000 MW bins of N.Y.C. actual load, May to November 2025 against May to November 2026 (`C-load-matched.csv`, figure C4):

| city load, MW | hours before / after | congestion RT before → after | J − G RT | J − A RT | DART in J |
|---|---|---|---|---|---|
| under 5,000 | 1,407 / 1,261 | $0.28 → $1.69 | $0.53 → $0.18 | $3.66 → $6.17 | +$2.05 → +$0.98 |
| 5,000 - 6,000 | 1,817 / 1,737 | $0.49 → $0.63 | $0.91 → $0.85 | $5.76 → $6.43 | +$1.46 → +$0.95 |
| 6,000 - 7,000 | 966 / 1,078 | $1.10 → $2.39 | $1.48 → $1.62 | $4.07 → $9.55 | +$2.18 → −$0.61 |
| 7,000 - 8,000 | 525 / 657 | $1.34 → $2.28 | $1.88 → $2.99 | $4.62 → $11.90 | −$0.76 → −$1.92 |
| over 8,000 | 422 / 401 | $36.65 → $36.62 | $28.22 → $11.98 | $47.52 → $50.26 | −$46.57 → −$10.98 |

At the same city load the real-time congestion component was higher after the line in four bins of five and unchanged to within three cents in the top one. The city premium over G was within a dollar in the four ordinary bins and fell from $28 to $12 in hours above 8,000 MW, which are 422 hours in 2025 that include the June and July heat and 401 in 2026 that include 1 to 3 July. The basis over A was wider after the line in every bin. Restricted to the 15:00 to 21:00 block the picture is the same, with the top bin's city premium falling from $53 to $15 (`C-load-matched-evening.csv`).

**Within 2026, the hours the line ran look different, and the reason is partly the line and partly who schedules it.** Splitting the after-window by the line's state and the city's load (`C-by-state-load.csv`):

| city load, MW | state | hours | congestion RT | J − G RT | J − A RT |
|---|---|---|---|---|---|
| 5,000 - 6,000 | idle, limit posted | 936 | $0.88 | $1.20 | $6.50 |
| | full output | 226 | $0.05 | $0.22 | $4.98 |
| | limit zero | 198 | $1.33 | $0.98 | $8.99 |
| 6,000 - 7,000 | idle | 701 | $2.55 | $2.71 | $9.86 |
| | full | 92 | $0.04 | −$5.33 | $4.65 |
| | limit zero | 212 | $3.69 | $1.46 | $12.50 |
| 7,000 - 8,000 | idle | 352 | $3.73 | $4.39 | $14.72 |
| | full | 96 | $0.65 | $1.09 | $7.21 |
| | limit zero | 129 | $0.56 | $1.41 | $10.23 |
| over 8,000 | idle | 81 | $12.71 | $7.09 | $22.81 |
| | full | 124 | $31.92 | $7.91 | $48.13 |
| | limit zero | 115 | $60.22 | $21.97 | $74.51 |

In the three ordinary bins, hours with the line at 1,250 MW carried almost no real-time congestion in the city, $0.04 to $0.65, and a city premium of 22 cents to $1.09, against $0.88 to $3.73 and $1.20 to $4.39 in idle hours at the same load. That is the size of effect 1,250 MW of in-city supply should have on the in-city constraints, and it is the clearest thing in the note. It is not a controlled comparison. Hydro-Québec schedules the line day-ahead into the hours it expects to be dear, and in the top bin the ordering reverses: the line's full-output hours there carried $32 of congestion against $13 idle, because the hours it chose were 1 to 3 July. Both halves of the table are selection as much as effect. The honest reading is that the line relieves the city's own network when it runs, that it ran in a fifth of the hours, and that the hours in which the city is actually expensive are hours in which the constraint is not in the city.

![](figures/C4-load-matched.png)

## 4. The hour of day

The shape of the city's real-time congestion through the day changed between the two summers (`C-hour-profile.csv`, figure C3). In May to November 2025 the component was $15.06 at 15:00, $19.87 at 16:00, $28.37 at 17:00 and $4.39 at 18:00. In 2026 the same hours printed $11.61, $11.57, $16.95 and $14.36, and the midday hours rose: 11:00 to 14:00 went from $1.97, $2.02, $1.43 and $4.32 to $5.52, $4.50, $9.46 and $7.72. The city premium over G at 17:00 fell from $22.62 to $5.02; at 18:00 it rose from $2.23 to $5.06.

The line's schedule peaks at 18:00 and 19:00. The hour whose congestion fell most, 17:00, is an hour the line was at full output in 27% of days; the hour whose congestion rose most, 18:00, is the one it was at full output in 41% of days. Hour-of-day means over 214 days are dominated by a handful of them, and the 2026 handful, 1 to 3 July and 14 to 16 July, had their worst hours at 13:00 and 18:00. The shape moved; the total did not; and the hours the line was scheduled into are not the hours that got cheaper.

![](figures/C3-hour-of-day.png)

## 5. June and July, isolated

**June: available, unused.** The posted limit was 1,250 MW in all 720 hours of June and the line delivered 58 GWh, a 6.5% load factor, with two days near 930 MW on 1 and 2 June and nothing above 1,000 MW in the month. Zone J's real-time congestion component was $4.51 against $6.45 in June 2025, the city premium $3.66 against $2.14, the basis $15.28 against $13.10, on a city load of 6,397 MW against 6,353 and a peak of 10,014 against 10,834. June 2026 is the cleanest "before" month inside the after-window: the line existed, the market knew it existed, and it did not run. Nothing in the city's prices that month is attributable to it.

**July: three days of line, eighteen of outage, and a day-ahead premium real time did not pay.** The sequence, from `C-chpe-daily.csv` and the day table used for this section:

- 1 July, NYISO peak 29,541 MW: the line tripped; its posted limit averaged 299 MW over the day. Zone J real time averaged $320.70 with a congestion component of $199.50 and J − A of $212.70 in real time against $15.10 day-ahead. This is the day Week 4 narrated, with the Hudson Valley constraints at their cap.
- 2 July, the year's peak at 31,073 MW: the line came back in the morning and ran at 1,250 MW for ten hours. Congestion $130 in real time, $32 day-ahead.
- 3 July, 30,042 MW: the line at 1,250 MW all day. Congestion $80 in real time against $71 day-ahead; the city's day-ahead price was $42 above real time.
- 4 July, 09:00: the limit went to zero and stayed there until 01:00 on 23 July.

The outage window, 448 hours, had a mean NYISO load of 20,014 MW against 21,647 in the same hours of 2025, and a peak of 28,725 against 28,912. Zone J's real-time congestion component averaged $4.26, against $1.34 in the same days of 2025, and the day-ahead market priced $8.45. The window's DART in the city was +$13.37, and it is three warm days: on 14, 15 and 16 July the day-ahead market priced $13.70, $87.00 and $15.20 of city congestion and real time delivered $0.30, $41.70 and $2.80, so the city's day-ahead price was $54, $116 and $50 above real time. Lower Hudson Valley constraints bound 7, 15 and 7 day-ahead hours on those days. The outage's one visible price effect was a day-ahead risk premium for a city without its new line on the warmest days of the window, which real time did not validate; a 1 MW virtual supply in Zone J across every hour of those three days earned about $5,300 before charges. The other 376 hours of the window carried a congestion component of $2.22, most of it on the afternoon of 4 July and on 21 and 22 July, when the basis over A ran $43 and $61 a MWh with the city's own component under $10; the city premium over G was $1.37. The weather, not the cable, decided what the outage cost.

## 6. Interfaces and constraints

**Flows into the city.** The flows file names three paths that matter here and does not name UPNY-SENY; it has UPNY ConEd and Dunwoodie South (`SPR/DUN-SOUTH`), and this note uses those.

| interface | May - Nov 2025 mean MW | May - Nov 2026 | change | hours at 95% of limit, 2025 / 2026 |
|---|---|---|---|---|
| Central East | 1,358 | 1,660 | +302 | 13 / 81 |
| UPNY ConEd | 3,029 | 2,930 | −99 | 0 / 0 |
| Dunwoodie South | 1,967 | 1,708 | −259 | 0 / 2 |
| CHPE | | 259 | +259 | |

The city took about as much less from the north as the line brought in from Astoria, and the state pushed 300 MW more across Central East to get it there. Dunwoodie South's posted limit was also lower, 4,341 to 4,442 MW from June to September 2026 against 4,600 the year before.

**What bound.** Facility-hours binding in the day-ahead constraint file by the Week 4 corridor groups, May to November (`C-binding-monthly.csv`, figure C5):

| group | DA hours 2025 | DA hours 2026 | RT hours 2025 | RT hours 2026 | RT $ (sum of shadow × hours) 2025 | 2026 |
|---|---|---|---|---|---|---|
| New York City 138/345 kV | 10,180 | 3,651 | 2,811 | 2,050 | $68k | $124k |
| Dunwoodie-Sprain Brook 345 kV | 1,311 | 2,993 | 248 | 533 | $15k | $29k |
| Lower Hudson Valley | 725 | 246 | 262 | 213 | $67k | $181k |
| Central East | 203 | 195 | 22 | 92 | $0.4k | $4k |

The city's own constraints bound a third as often day-ahead and a quarter less in real time, and the one that touches the line's landing point almost disappeared: `ASTANNEX 138 ASTORIAE 138 1`, the 138 kV tie out of Astoria Annex, bound 3,246 day-ahead hours in May to November 2025 at a mean shadow price of $7 to $21 per MW, and 6 hours in 2026. Its decline began in March 2026, 24 hours against 178 in February, before the line flowed, which puts it with the interconnection works at the substation rather than with the energy. Goethals to Gowanus 345 kV went from 1,074 to 283 hours, Fox Hills to Greenwood 138 kV circuit 2 from 594 to none, Fresh Kills to Willowbrook from 486 to 135. In the same months the Dunwoodie to Shore Road 345 kV cable went from 386 to 1,145 day-ahead hours and the Sprain Brook 345 kV line beside it from 324 to 1,082, on the lower posted limit.

None of this is where the money was. The New York City group's real-time shadow dollars rose from $68 thousand to $124 thousand, and the two largest single items after the line were Chester to Shoemaker, $153 thousand in 105 real-time hours and $134 thousand in 157 day-ahead hours against $2 thousand in 17 real-time hours the summer before, and Fox Hills to Greenwood 138 kV circuit 1 on Staten Island, $34 thousand in 186 real-time hours against $5 thousand. The city's cheap, frequent constraints got rarer; the expensive, rare ones upstream of it got more expensive. A line that lands in Queens cannot touch Orange County.

![](figures/C5-binding-by-group.png)

## 7. The market's position in the city

Scheduled virtuals in Zone J from the P-59 zonal bid-load file (`C-virtuals-zone-j-monthly.csv`): virtual load averaged 300 MW an hour in May to November 2025 and 280 MW in 2026; virtual supply 85 and 104 MW. The market stayed net virtual load in the city, long real time, at −215 MW net supply before and −176 MW after, and in October and November 2026 scheduled the least virtual load of the two years, 182 and 189 MW against 257 and 243. Read with note B's finding that virtual load in Zone J loses money in most months, this is a market that trimmed a losing position by 40 MW, not one that repositioned for a cheaper city.

## 8. Did and did not

What 1,250 MW into Zone J did in its first seven months:

- Delivered 1.33 TWh, 21% of nameplate, in an evening shape chosen by Hydro-Québec, with a sixth of it offset by a larger export to Québec at Chateauguay.
- Took the city's own 138 kV constraints out of the day-ahead solution most of the time, the one at its landing point entirely.
- Replaced 100 to 260 MW of the city's imports from the north on average.
- In the ordinary-load hours it ran, left the city's real-time congestion component near zero and its premium over Zone G under a dollar.

What it did not do:

- Lower the city's congestion component on average, in any load bin, or day-ahead.
- Narrow the city premium over Zone G outside the hours of the 2025 heat.
- Narrow the upstate-downstate basis, which widened from the half it cannot reach.
- Change where the congestion dollars are: in the Hudson Valley on the few hot afternoons, in both years.
- Move the virtual market's position in the city by more than 40 MW.
- Show in the desk's P&L (Week 8, section 2).

**For the desk.** The ladder trades the city's own DA-to-RT gap, and nothing here changes it: Zone J's DART in ordinary load is within a dollar of where it was, and the tail days are still Hudson Valley days. For the Phase 2 congestion desk the plan describes, the line adds two variables and removes none. The posted limit in the flows file is public before the close and says whether the city's 138 kV set is likely to be out of the solution; the schedule is not public and is itself a day-ahead price signal, since Hydro-Québec puts the line into the hours it expects to be dear. A paired virtual between G and J should expect a smaller and steadier DA spread, about $1.50, and no change in the Central East and Chester-to-Shoemaker exposure that pays and costs the A-to-J pair. The first winter, with the line at 630 MW mean in November and 1,250 MW through its last three days, is the test this note cannot run: the city's winter premium is gas, not transmission, and a line that displaces in-city gas on a cold evening is a different object from the one measured here.

## 9. What this note cannot say

Seven months is one summer, and the summer of 2026 was milder on average than 2025 with a higher single peak. Hydro-Québec's choice of hours makes every comparison between hours with and without the line a comparison of the hours it chose. The public file has the real-time schedule and the posted limit, not the day-ahead schedule, so the day-ahead market's view of the line each morning is inferred from prices rather than read. The 138 kV change at Astoria Annex is dated by the constraint file and attributed to the interconnection by timing alone. And the sign convention on the Chateauguay tie is taken from NYISO's transfer-limit postings, which label its forward direction as import; if the file were the other way round, the round trip in section 1 would be an addition, and the conclusions about Zone J's prices would not change.

## Files

`desk research chpe` writes everything in this note from the store: `C-chpe-monthly.csv`, `C-chpe-daily.csv`, `C-outages.csv`, `C-chpe-by-hour.csv`, `C-zone-j-monthly.csv`, `C-periods.csv`, `C-load-matched.csv`, `C-load-matched-evening.csv`, `C-by-state.csv`, `C-by-state-load.csv`, `C-hour-profile.csv`, `C-interfaces-monthly.csv`, `C-hq-round-trip.csv`, `C-binding-monthly.csv`, `C-astoria-annex-monthly.csv`, `C-facility-shift-da.csv`, `C-facility-shift-rt.csv`, `C-virtuals-zone-j-monthly.csv`, and figures C1 to C5, all under `notes/figures/`. The code is `src/nyiso_desk/research/chpe.py`; the corridor groups and interface names are Week 4's (`research/congestion.py`). The July day table in section 5 is the Zone J panel from `zone_j_panel` averaged by day.

## Sources

- NYSERDA, Tier 4 program page (commercial operation 13 May 2026): https://www.nyserda.ny.gov/All-Programs/Large-Scale-Renewables/Tier-Four
- NYSERDA, Tier 4 fact sheet 2023 (10.4 million MWh a year): https://www.nyserda.ny.gov/-/media/Project/Nyserda/Files/Publications/Fact-Sheets/LSR-tier4-fact-sheet-2023.pdf
- NYSERDA, completion of CHPE celebrated, 16 June 2026: https://www.nyserda.ny.gov/About/Newsroom/2026-Announcements/2026-06-16-Governor-Hochul-Celebrates-Completion-Of-Champlain-Hudson-Power-Express-Project
- Gothamist, the line down for the rest of July: https://gothamist.com/news/as-nyc-sizzles-a-6-billion-power-line-from-canada-is-still-on-the-fritz
- MIT Technology Review, 23 July 2026, on the cable fault: https://www.technologyreview.com/2026/07/23/1140739/power-line-grid-chpe/
- CTV News, the second shutdown of July: https://www.ctvnews.ca/montreal/article/line-powered-by-hydro-quebec-in-new-york-city-goes-down-for-second-time-this-month/
- Energy Central, 28 July 2026, the line scheduled back for 1 August: https://www.energycentral.com/renewables/post/news-the-beleaguered-line-sending-canadian-hydro-to-nyc-is-back-in-tzdXcfORQ7iIakO
- NYISO transfer-limitation posting with forward (import) and reverse (export) columns for the HQ interfaces: https://mis.nyiso.com/public/pdf/ttcf/20260616ttcf.pdf
- NYISO public data through gridstatus: day-ahead and real-time zonal LBMP with components, 5-minute interface flows and limits, limiting constraints, zonal actual load, P-59 zonal bid load.
