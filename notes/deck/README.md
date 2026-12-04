# The ten-slide deck

Week 11's deck, the memo in ten slides for someone who reads it alone. It leads with the live
desk and keeps the research as support. The slides are built as a hosted slide deck from
the text below and the five figures named beside it, all of which are in `notes/figures/`;
the exported PDF is dropped into this folder as `nyiso-virtual-desk.pdf` when the deck changes.
The text here is the source of record, so a reader without the PDF loses nothing but the layout.

Palette: toned white `#F7F8FB` and `#EAEFF8`, navy `#0F172A`, cobalt headings `#1D4ED8`, red
accent `#DC2626`. Type: Space Grotesk for headings, IBM Plex Sans for text.

## 1. Cover

**A paper-traded virtual desk on NYISO, run live from a public repository.** Virtual supply and
virtual load bids at the eleven New York zones, priced from a quantile forecast of the real-time
price and committed by a scheduled job before the 05:00 ET close. Settled on real time net of
NYISO's charge. Public data only: no account, no key.

## 2. The desk, every operating day

| 03:30 ET, D−1 | Before 05:00 | 11:30 ET | D+1 |
|---|---|---|---|
| Build the information set: nine feeds, a 45-day window, the day's rows under the 05:00 cutoff rules, the month's committed model. | Commit the sheet: the frozen ladder, supply at q60, q75, q90, load at q40, q25, q10, sized by CVaR; the sheet lands in the repository before the close. | Record what cleared: the posted day-ahead price decides which steps cleared, how far in the money, and our share of the market's virtual MW. | Settle on real time: each cleared MWh on the hourly real-time price, net of the $0.1333 charge; the dashboard and the weekly notes rebuild. |

Switched on 2 December 2026. The dashboard counts operating days, settled P&L at the actual
charge and at the ladder's assumed $0.50, the clean-day streak the plan asks for, and the
forecast's live calibration. A late sheet, a stand-down or a failed job opens a GitHub issue.

## 3. What a virtual transaction is

A financial bid in the day-ahead market with no generator and no load behind it. It clears
against the day-ahead price and is settled on the real-time price, so it trades the spread
between the two and nothing else. Virtual supply earns DA − RT − charge; virtual load earns
RT − DA − charge. Worked example: 5 MW of virtual supply at N.Y.C. for hour 18, offered at $48.
Day-ahead clears at $52 and real time settles at $40: 5 × (52 − 40) − 5 × $0.1333 = $59.33.
Had real time printed $140, the same step loses $440.67.

## 4. The premium is in the median hour and lost in the tails (note A)

$1 to $7: the median day-ahead minus real-time spread per MWh, in every zone and every year since
2021. 54% to 68%: the share of hours in which day-ahead beat real time. Yet a trader who sold
day-ahead at New York City every hour since 2021 lost about $32,000 per MW; the top 1% of hours
carry swings of $150 to $2,900 per MWh. Figure `A1-dart-by-zone-year.png`.

## 5. A forecast that beats honest baselines out of sample (Week 6)

56 of 59 months in which one model beats all four baselines, and every one of the 55 zone-years.
18% to 22% lower pinball loss than yesterday's day-ahead curve with its own error distribution.
Refit monthly on all earlier data, never shown the month it predicts, parameters fixed before
the first run. The median is honest, undercut 51% of the time; the 90% band holds 82% of
outcomes. Figure `W6-2-reliability.png`.

## 6. Nine fixed numbers on the quantiles (Week 7)

$1.30 per MWh net of a $0.50 charge over 1,795 days, Sharpe 1.1, hit rate 57%. 97% of the P&L in
the best 1% of days, eighteen of them; January 2026 alone carries 59%. Supply at the 60th, 75th
and 90th quantiles plus the charge, load at the 40th, 25th and 10th minus it, each step sized by
a CVaR(95%) budget and capped. Maximum drawdown $485 thousand, worst day −$238 thousand.
Figure `W7-1-cumulative-pnl.png`.

## 7. The money is winter money, and the tail is bounded (Week 8)

$4.41 against $0.24 per MWh in winter against summer; 21% of the MWh earn 72% of the money at a
winter Sharpe of 1.8. 6.5 budgets: the worst day against the mean daily CVaR budget, with 98.4%
of days inside the bound. The live ladder was chosen on 2022 to 2023 from twenty-four candidates
by a rule written before the grid ran; held out on 2024 to November 2026 it earns $0.88 per MWh
at a Sharpe of 1.5. Elliott cost $109 thousand. Refit on a shuffled target, the model collapses
to a climatology. Figure `W8-4-grid.png`.

## 8. What 1,250 MW into Zone J did and did not do (note C)

1.33 TWh from May to November 2026, a 21% capacity factor, scheduled like an evening peaker, out
for eighteen and a half days in July. It did: take the city's 138 kV constraints out of the
day-ahead solution most of the time; replace 100 to 260 MW of imports from the north; leave the
city's congestion near zero in the ordinary-load hours it ran. It did not: lower the city's
congestion component on average, at matched load, or day-ahead; narrow the premium over Zone G
outside the 2025 heat; move the congestion dollars, which sit in the Hudson Valley on a few hot
afternoons in both years. Figure `C4-load-matched.png`.

## 9. What I got wrong, and what is open

Wrong: the charge ($0.50 assumed, $0.1333 actual, the backtest understated by about $0.37 per
MWh); the tails (82% coverage of the 90% band, inherited by the sizing); the morning (03:30 sees
one hour less than the backtest's 05:00); day one (no scheduled run fired on GitHub's side).
Open: concentration (eighteen days carry 97%); gas (no price in the store, and 2023 points at
it); one summer (note C's comparison, with Hydro-Québec choosing the hours).

## 10. Keep the desk live, then build the congestion desk

The record: five clean consecutive days, then eight or more weeks of settled P&L by February
2027. Version 2 of the model: widen or conformally scale the band, a gas-level regime feature, a
declared development window. Phase 2: the Zone J congestion desk, paired virtuals against
NYISO's TCC auction prices. A fresh clone reaches a backtest on the last three months with one
command, `make reproduce`, in about twenty minutes.
