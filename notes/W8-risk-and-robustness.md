# Week 8: Risk and robustness

*The Week 7 ladder taken apart by regime, charge and clearing assumption; the tail-risk accounting the plan asked for, stated as a bound; a shuffle-the-target test of the model pipeline; and a live configuration chosen on 2022 to 2023 and reported on 2024 to November 2026.* Written 2026-12-01. Reproduce with `uv run desk sim risk` and `uv run desk model leakage`.

## The claim

The Week 7 ladder's money is winter money: $4.41 per MWh from December to February at a Sharpe of 1.8, against $0.24 in summer, with Elliott's four days costing 3.5% of the total and Zone J's seven months after CHPE indistinguishable from the other ten zones' same months. The desk is a seller of tail risk that has kept 27 cents of each premium dollar, and the forecast's own CVaR bounded the daily loss on 98.4% of days, with the 1-in-100 day at one and a half times the mean daily budget and the worst day at six and a half. A dollar of price impact would take three quarters of the P&L, and each quarter dollar of charge costs seventeen cents per MWh. The model pipeline does not leak: refit on a shuffled target, it collapses to a climatology. The live ladder, chosen on 2022 to 2023 from twenty-four candidates by a rule written before the grid ran, keeps the Week 7 steps and moves the sizing to a $100 CVaR budget with a 10 MW cap; on the held-out 2024 to November 2026 window it earns $0.88 per MWh at a Sharpe of 1.5 with half the Week 7 drawdown, and over the whole window every year and every season is positive. It is frozen in `desk.yaml`, dated 2026-12-01, for Week 9 to run.

## 1. What was tested and how

Everything in sections 2 to 5 re-runs the Week 7 ladder (virtual supply at the 60, 75 and 90% quantiles plus the charge, virtual load at the 40, 25 and 10% quantiles minus it, $250 of CVaR per step, 5 MW cap) on the Week 6 walk-forward quantiles and slices or perturbs the result. No model is refit except in the leakage test, where that is the point. Section 6 is the one place a choice is made.

**Regimes.** Each regime is scored on its own calendar: the daily P&L series runs over every calendar day the regime contains, with zero on days nothing cleared, so a winter Sharpe ratio is a Sharpe over winter days and not a full-year series diluted with zeros. The splits are the plan's: winter (December to February) against summer (June to August) and the shoulders; the four days of Winter Storm Elliott (23 to 26 December 2022) in and out; and Zone J before and after the Champlain Hudson Power Express, which reached commercial operation in May 2026 (the posted limit was zero through March 2026 and the line lost about three weeks of July to a cable fault; note W4), with the twelve months before, the seven months after, July 2026 alone, the same seven months of 2025, and the other ten zones over the same windows for contrast.

**Charges.** The charge sits inside the offer price, so a higher charge does not just subtract from the P&L: it moves every step further from the median and changes which steps clear. The sensitivity re-prices the ladder at $0, $0.25, $0.50, $0.75, $1, $1.50 and $2 per MWh and re-scores it.

**Clearing.** A price taker's clearing assumption can be wrong in two ways. The steps whose offer sits within a dollar or two of the DA price are the ones a small price move, or the desk's own MW, would flip, and they are systematically the lowest-margin steps; the first test drops every cleared step whose offer was within $1, $2 and $5 of the DA as if it had not cleared. The second test clears every step at a price worse than the posted DA by $0.50, $1 and $2, which is what the desk's own MW do to the price if they are not negligible. A uniform fill fraction scales every dollar figure and leaves every ratio alone, so it is not tabulated.

**The tail bound.** For each day, the budgeted CVaR is the sum over the day's cleared steps of the forecast's CVaR per MWh times the MWh: the loss the desk expected if every step landed in its worst 5%. The realised daily loss is set against it. Across steps, the realised loss per MWh in the worst 5% of cleared steps is set against the forecast CVaR those steps carried, which measures how far the Week 6 tails are off in the units that matter for sizing.

**Leakage.** Six months spread across the test window (July 2022, January 2023, January 2024, January 2025, January 2026, July 2026) are refit with the training target randomly permuted and the test target untouched. A pipeline whose features carry the target of the same row, through a lag computed on the wrong day, a trailing window that includes the day, or a publish time set after the fact, keeps some of its skill with a shuffled target. An honest one falls to a climatology and loses to every baseline.

**The configuration grid.** Twenty-four ladders: both sides or supply only; the full three steps, the top two (q75 and q90) or the top one (q90), with the load side mirrored; a margin of $0 or $2 per MWh beyond the quantile and the charge; and either the Week 7 sizing ($250 budget, 5 MW cap) or a sizing the CVaR governs ($100 budget, 10 MW cap). The selection rule, fixed before the grid ran: the highest Sharpe on the development window, January 2022 to December 2023, among candidates that clear at least 300 MWh a day on that window. The held-out window, January 2024 to November 2026, is reported for every candidate and plays no part in the choice. The candidates were motivated by the Week 7 note, which saw the whole window, so the held-out numbers are out of sample with respect to the selection but not with respect to the design of the grid; that is said once here and again where the result is reported.

## 2. Regimes

![Regimes](figures/W8-2-regimes.png)

All rows are the Week 7 ladder, net of the $0.50 charge, each scored on its own calendar of days.

| Regime | Days | Cleared MWh | Net P&L | Per MWh | Sharpe | Max drawdown | Worst day |
|---|---|---|---|---|---|---|---|
| All zones, all days | 1,795 | 2,336,206 | $3,039,530 | $1.30 | 1.12 | $485,209 | −$237,780 |
| Winter, Dec-Feb | 420 | 493,186 | $2,172,848 | $4.41 | 1.82 | $679,683 | −$237,780 |
| Summer, Jun-Aug | 460 | 578,412 | $140,962 | $0.24 | 0.38 | $553,555 | −$122,553 |
| Shoulder, Mar-May and Sep-Nov | 915 | 1,264,607 | $725,720 | $0.57 | 1.21 | $184,106 | −$134,719 |
| Elliott, 23-26 Dec 2022 | 4 | 3,567 | −$108,783 | −$30.49 | | | −$188,371 |
| All days without Elliott | 1,791 | 2,332,638 | $3,148,312 | $1.35 | 1.19 | $485,209 | −$237,780 |
| Zone J, Jan 2022 - Apr 2026, before CHPE | 1,581 | 193,651 | $205,050 | $1.06 | 0.83 | $61,422 | −$24,485 |
| Zone J, May 2025 - Apr 2026, the year before | 365 | 42,566 | $146,270 | $3.44 | 1.57 | $55,809 | −$17,949 |
| Zone J, May - Nov 2026, after CHPE | 214 | 24,517 | $14,386 | $0.59 | 1.00 | $16,076 | −$5,696 |
| Zone J, Jul 2026, the cable fault | 31 | 2,433 | −$1,012 | −$0.42 | | $3,162 | −$1,849 |
| Zone J, May - Nov 2025, same months a year earlier | 214 | 26,524 | −$34,313 | −$1.29 | −1.91 | $52,307 | −$10,914 |
| Other ten zones, May - Nov 2026 | 214 | 235,956 | $102,186 | $0.43 | 0.82 | $140,624 | −$64,395 |
| Other ten zones, May - Nov 2025 | 214 | 258,749 | −$216,417 | −$0.84 | −1.36 | $416,426 | −$115,687 |

**Winter carries it.** Twenty-one percent of the MWh earn seventy-two percent of the money, at $4.41 per MWh and a Sharpe of 1.8 on the winter calendar. The price is a $680 thousand drawdown on that same calendar: January and February 2022 are a winter drawdown that no other season is there to heal. Summer earns $0.24 at a Sharpe of 0.4; the June 2025 heat is in it and the desk is barely paid for being there. The shoulders are the steadiest, $0.57 at a Sharpe of 1.2 with the smallest drawdown.

**Elliott cost 3.5% of the P&L.** The four days lost $109 thousand, $30 per MWh, on 3,567 MWh: the CVaR had already cut the steps to a quarter of their normal size (Week 7, section 7), so the storm that made virtual load $14.7 million for the market (note B) cost the ladder a tenth of what 16 January 2022 did. Without the four days the desk earns $1.35 per MWh at a Sharpe of 1.19.

**CHPE does not show in the P&L, and the table says why.** Zone J earned $0.59 per MWh in the seven months after the line came in, against −$1.29 in the same months of 2025. The other ten zones went from −$0.84 to +$0.43 over the same two windows. The improvement is the year, not the line: the summer of 2025 had the heat waves and the summer of 2026 did not. The cable-fault month lost $0.42 per MWh on 2,433 MWh, too little to read. What is true is that Zone J after CHPE was the calmest it has been in the data, a worst day of −$5,696 and a drawdown of $16 thousand against −$10,914 and $52 thousand the year before, and that the same calm shows upstate. Whether the line did something to Zone J that the ladder cannot see in seven months of P&L is note C's question, to be answered with prices, congestion components and flows, not with this desk's money.

## 3. Charges and clearing

![Charges](figures/W8-1-charges.png)

**Charges.** The charge sits inside the offer, so each step of it moves the ladder out and drops the thinnest trades.

| Charge, $/MWh | Clear rate | Cleared MWh | Net P&L | Per MWh | Sharpe | Max drawdown |
|---|---|---|---|---|---|---|
| 0.00 | 20.6% | 2,624,478 | $4,342,618 | $1.66 | 1.59 | $459,211 |
| 0.25 | 19.5% | 2,476,898 | $3,658,354 | $1.48 | 1.35 | $476,960 |
| 0.50 | 18.5% | 2,336,206 | $3,039,530 | $1.30 | 1.12 | $485,209 |
| 0.75 | 17.5% | 2,200,975 | $2,484,925 | $1.13 | 0.92 | $559,859 |
| 1.00 | 16.6% | 2,073,467 | $1,992,114 | $0.96 | 0.74 | $679,356 |
| 1.50 | 14.9% | 1,839,342 | $1,143,943 | $0.62 | 0.43 | $972,235 |
| 2.00 | 13.4% | 1,632,153 | $446,922 | $0.27 | 0.17 | $1,299,735 |

Each quarter dollar of charge costs about $0.17 per MWh and a fifth of a Sharpe point. At $1 the desk keeps two thirds of its P&L and two thirds of its Sharpe. At $2 it is still positive per MWh, because repricing has dropped the steps that lose, but the Sharpe is 0.17 and the drawdown has nearly tripled: not a desk anyone would run. The Week 7 breakeven of $1.80 assumed the ladder did not reprice; with repricing the P&L is above zero at $2 and the question is moot, because the desk is dead well before. The actual charge is still the plan's placeholder; confirming it against NYISO's Rate Schedule 1 and any uplift allocated to virtuals is the first item on the Week 9 list.

**Clearing.** Two ways the price-taker assumption can fail, measured on the $0.50 ladder.

| Test | Value | Cleared steps affected | Cleared MWh | Net P&L | Per MWh | Sharpe | Max drawdown |
|---|---|---|---|---|---|---|---|
| Marginal steps not cleared | within $1 of the DA | 19.5% | 1,839,342 | $2,983,285 | $1.62 | 1.12 | $473,060 |
| | within $2 | 34.9% | 1,449,993 | $2,844,158 | $1.96 | 1.08 | $471,256 |
| | within $5 | 62.2% | 771,310 | $2,656,374 | $3.44 | 1.04 | $434,897 |
| Clearing price worse by | $0.50 | all | 2,336,206 | $1,871,427 | $0.80 | 0.69 | $763,585 |
| | $1.00 | all | 2,336,206 | $703,324 | $0.30 | 0.26 | $1,226,761 |
| | $2.00 | all | 2,336,206 | −$1,632,881 | −$0.70 | −0.60 | $3,069,821 |

The marginal steps are nearly worthless. Dropping every step whose offer sat within $5 of the DA price removes 62% of the cleared steps and 13% of the P&L, and raises the P&L per MWh to $3.44: the money is in the steps the DA cleared by a wide margin, which is the q90 story of Week 7 again. Partial clearing at the margin is not the risk. Price impact is. If the desk's own MW move the zonal DA by $0.50 against it, 38% of the P&L is gone; at $1, 77%; at $2 the desk loses $1.6 million. The ladder's average position of 54 MW in an hour is a few percent of the scheduled virtual volume, and whether that moves a zonal price by fifty cents cannot be read from public data. It is the first thing the live desk can measure, by comparing its own offers with the DA that posts six hours later, and the reason the live ladder stays small.

## 4. How much of the P&L is selling tail risk, and what bounds it

![The tail bound](figures/W8-3-tail-bound.png)

**How much of the P&L is selling tail risk.** All of it, in the sense that the desk's income is a premium collected inside the forecast band and its losses are paid outside it. Net of charges, the hours inside the 90% band earned $11,108,325 and the hours outside it lost $8,068,795, so the desk kept 27 cents of each premium dollar. By year the tail took back 96% of the premium in 2022, 55% in 2023, 78% in 2024, 102% in 2025 and 38% in 2026. The two good years are the two in which the day-ahead market overpaid for a winter it feared, January 2024 and January 2026; the losing year is the one in which the tail arrived in June without being priced.

**What bounds it.** The ladder's own bound is the budgeted CVaR: for each day, the sum over the cleared steps of the forecast's expected loss per MWh in its worst 5% times the MWh cleared, which is the loss the desk had already accepted when it sized the steps. Over 1,795 days:

| | Week 7 ladder |
|---|---|
| Mean daily budgeted CVaR | $37,758 on 1,302 MWh |
| Days with a loss | 749 (42% of days) |
| Days the loss exceeded the day's budget | 29 (1.6% of days, 3.9% of loss days) |
| Loss as a share of the budget on loss days: median, 95th percentile, worst | 0.16, 0.83, 5.89 (16 Jan 2022) |
| Daily loss: 95th percentile, 99th percentile, worst | $22,583, $60,596, $237,780 |
| Worst day as a multiple of the mean daily budget | 6.3 |
| Cleared steps whose loss per MWh exceeded their own CVaR (nominal: under 5%) | 5.8% |
| When it did: median and 90th-percentile multiple of the CVaR | 1.6, 4.5 |
| Realised loss per MWh in the worst 5% of cleared steps, pooled, against the mean forecast CVaR | $99 against $39 |

Read in two halves. On the typical day the budget is generous: the median loss day loses a sixth of its budget and the loss stayed under the budget on 98.4% of days, so the forecast's tail, thin as Week 6 found it, is an honest bound on a normal day. On the rare day it is not: the worst day lost 5.9 times its budget, and the 1-in-100 daily loss is 1.6 times the mean daily budget. At the step level the forecast is nearly honest in frequency, 5.8% of cleared steps lost more than their CVaR against a nominal ceiling of 5%, and dishonest in size: when a step blew through its CVaR it lost 1.6 times it at the median and 4.5 times at the 90th percentile. The pooled comparison, $99 realised against $39 budgeted, overstates the gap, because the worst 5% of a pool of steps selects the fattest-tailed steps while each step's CVaR is its own conditional mean; but the direction is not in doubt.

**The bound, stated.** For a ladder sized on the Week 6 quantiles, the empirical rule across five years is that the 1-in-100 daily loss is about one and a half times the mean daily budgeted CVaR and the worst day about six and a half times it. Both ladders in this note obey it: the Week 7 ladder at 1.6 and 6.3, the frozen one at 1.5 and 6.5 (section 6). A desk that must keep its worst day under a figure should set its daily budget at a seventh of that figure. The budget is a bound on the loss the forecast can see; the loss it cannot see has been under seven budgets so far, and the gap between the two is the price of the thin tails, which version 2 of the model should close before the ratio is leaned on.

## 5. The leakage test

![Leakage](figures/W8-5-leakage.png)

Six months, each refit once with the training target permuted and scored on the month's real outcomes. Mean pinball loss over the nine quantiles, $/MWh; lower is better.

| Month | Real model | Shuffled target | Seasonal | DA lag 1 | Persistence | Last week | Real model's skill over the shuffled one |
|---|---|---|---|---|---|---|---|
| Jul 2022 | 8.49 | 16.57 | 10.71 | 10.24 | 14.34 | 14.31 | 0.49 |
| Jan 2023 | 5.18 | 6.33 | 18.85 | 5.78 | 8.11 | 14.91 | 0.18 |
| Jan 2024 | 5.51 | 7.67 | 8.90 | 7.50 | 8.86 | 12.79 | 0.28 |
| Jan 2025 | 11.10 | 28.48 | 14.52 | 12.34 | 17.94 | 21.41 | 0.61 |
| Jan 2026 | 16.34 | 43.40 | 27.90 | 36.35 | 27.12 | 34.91 | 0.62 |
| Jul 2026 | 8.62 | 12.95 | 14.24 | 14.51 | 17.04 | 19.19 | 0.34 |
| Mean | 9.21 | 19.23 | 15.85 | 14.45 | 15.57 | 19.58 | |

The shuffled model loses to the seasonal baseline by 19% on average, to yesterday's DA by 36% and to persistence by 12%, and the real model beats it by 18% to 62% in every month. It does beat all four baselines in July 2026 and three of the four in January 2023 and January 2024, and that deserves a sentence, because a reader looking for a leak would start there. What the shuffled model has learned is the unconditional distribution of real-time prices since 2021: its median moves between $30 and $50 across an entire month, with a standard deviation of $1 to $2 against $12 to $60 for the real model; its 90% band is $100 to $128 wide whatever the hour; and its correlation with the outcome runs from −0.38 to +0.21, against 0.27 to 0.71 for the real model. That is a climatology, and a climatology with a wide fixed band loses less to a spike month than a baseline whose 56-day residual window was quiet when the month began, which is what July 2026 and the two Januaries were. Its coverage says the same: the 90% band holds 98% of outcomes in the calm January of 2023 and 57% in the spikes of January 2026, where the real model holds 79% and 85%. Nothing about the day reaches the shuffled model through the features. The pipeline does not leak.

What the test covers and does not. It covers the feature pipeline, the lags, the trailing windows and the walk-forward split, on six of fifty-nine refits. It does not test the store's publish-time assumptions, which the Week 2 audit and the Week 6 cross-check of the panel against the per-day information set cover, and it does not test the baselines, which are built by the same panel and would carry the same leak if there were one.

## 6. The live configuration

![The grid](figures/W8-4-grid.png)

The thirteen candidates that cleared at least 300 MWh a day on the development window, in the order of the selection criterion. The eleven below the floor are in `figures/W8-grid.csv`; all eleven trade the q90 step alone or the top two steps on the supply side only, and none beats the chosen one on the held-out window.

| Sides | Steps | Margin | Sizing | Dev MWh/day | Dev $/MWh | Dev Sharpe | Held-out MWh/day | Held-out $/MWh | Held-out Sharpe | Held-out drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| both | q60/q75/q90 | $0 | $100, 10 MW | 1,523 | 0.75 | **1.81** | 1,485 | 0.88 | 1.50 | $225,543 |
| both | q60/q75/q90 | $2 | $100, 10 MW | 849 | 1.05 | 1.81 | 744 | 1.59 | 1.51 | $165,242 |
| both | q75/q90 | $0 | $100, 10 MW | 679 | 1.03 | 1.78 | 587 | 1.95 | 1.59 | $126,351 |
| supply only | q60/q75/q90 | $2 | $100, 10 MW | 383 | 1.89 | 1.67 | 549 | 2.15 | 1.53 | $150,134 |
| both | q75/q90 | $2 | $100, 10 MW | 345 | 1.44 | 1.58 | 269 | 3.72 | 1.45 | $87,548 |
| supply only | q60/q75/q90 | $0 | $100, 10 MW | 627 | 1.27 | 1.57 | 1,008 | 1.30 | 1.55 | $151,716 |
| both | q60/q75/q90 | $0 | $250, 5 MW (Week 7) | 1,382 | 0.73 | 0.91 | 1,247 | 1.73 | 1.25 | $470,065 |
| both | q60/q75/q90 | $2 | $250, 5 MW | 911 | 0.89 | 0.78 | 737 | 2.87 | 1.24 | $457,612 |
| both | q75/q90 | $0 | $250, 5 MW | 577 | 0.94 | 0.77 | 463 | 3.81 | 1.30 | $338,293 |
| supply only | q60/q75/q90 | $0 | $250, 5 MW | 722 | 1.06 | 0.70 | 921 | 2.39 | 1.28 | $356,326 |
| supply only | q60/q75/q90 | $2 | $250, 5 MW | 520 | 1.29 | 0.64 | 579 | 3.70 | 1.27 | $356,693 |
| supply only | q75/q90 | $0 | $250, 5 MW | 320 | 1.36 | 0.63 | 364 | 4.88 | 1.32 | $271,835 |
| both | q75/q90 | $2 | $250, 5 MW | 357 | 1.11 | 0.59 | 253 | 6.65 | 1.25 | $335,668 |

**One dimension decides.** Every candidate sized by a $100 budget and a 10 MW cap beats every candidate sized the Week 7 way, on the development window (Sharpe 1.57 to 1.81 against 0.59 to 0.91) and on the held-out one (1.45 to 1.59 against 1.24 to 1.32), with drawdowns a third the size. With the smaller budget the CVaR governs the step size most of the time instead of the cap: steps go to 10 MW in calm hours and shrink to a few MW when the forecast tail widens. The steps, the margin and the sides move the numbers much less, and the held-out Sharpe of the thirteen tracks the development Sharpe with a correlation of 0.94, so the selection is not noise.

**The selection and what it bought.** The rule picks the full ladder on both sides with no margin and the CVaR-governed sizing, development Sharpe 1.81. On the held-out window it ranks fifth of thirteen by Sharpe, 1.50 against the best 1.59, which is what an honest selection should look like. Against the Week 7 ladder on the same held-out window it has a Sharpe of 1.50 against 1.25, a drawdown of $226 thousand against $470 thousand, a worst day of −$152 thousand against −$165 thousand, and a P&L of $1.38 million against $2.30 million on 19% more MWh: $0.88 per MWh against $1.73. The CVaR-governed desk trades more in the hours that pay little and less in the hours that pay a lot, which is the trade a risk limit is supposed to make. It kept the load side, because the load side was positive on 2022 and 2023; the held-out window says the load side earned $0.21 per MWh at a 45% hit rate, which is Week 7's coin flip again, and the live desk carries it because the rule said so.

**The frozen ladder.** It is in `desk.yaml` under `ladder:` and `desk sim bids` reads it. Over the whole window, 2022 to November 2026, with the usual warning that 2022 and 2023 chose it:

| | Frozen ladder, all 1,795 days |
|---|---|
| Net P&L on cleared MWh | $2,222,008 on 2,693,698 MWh, $0.83 per MWh |
| Sharpe, hit rate of days | 1.59, 57% |
| Maximum drawdown, worst day | $225,543; 29 Apr 2024, −$151,702 |
| By year, $/MWh and Sharpe | 2022: 0.74, 1.20; 2023: 0.76, 2.43; 2024: 0.20, 0.55; 2025: 0.17, 0.42; 2026: 2.60, 2.77 |
| By season, $/MWh and Sharpe | winter 1.63, 1.36; summer 0.67, 1.80; shoulder 0.68, 1.88 |
| January 2026, and without it | $785,676 (35% of the total); without it $0.54 per MWh at a Sharpe of 1.37 |
| Best 1% of days | 62% of the P&L (Week 7: 97%) |
| Sizing | mean step 7.0 MW; 41% of steps at the 10 MW cap, 32% under 5 MW; the mean step fell to 3.7 to 4.1 MW in January 2022, February 2022, January and February 2025 and December 2025 |
| Tail accounting | inside the band +$7,786,308, in the tail −$5,564,301: 28 cents kept per premium dollar |
| Tail bound | mean daily budget $23,426; loss over budget on 25 days (1.4%); 1-in-100 daily loss $34,253 (1.5 budgets); worst day 6.5 budgets |

Every year is positive, every season has a Sharpe above 1.3, and the best eighteen days carry 62% of the money instead of 97%. That is what a budget that governs buys: less money, far more of it from ordinary days. The 2026-07-01 bid sheet under this ladder has 1,251 steps, 3,091 MW of virtual supply and 3,731 MW of virtual load summed over the hours.

**What the selection is not.** The grid's dimensions were chosen after the Week 7 note, which saw the whole window, said that the load side was a coin flip and that a desk that wanted the CVaR to govern would set the cap higher and the budget lower. The held-out numbers are out of sample with respect to the choice among the twenty-four, and not with respect to the decision to put those twenty-four on the table. The next configuration decision, if there is one, will be made on data the live desk has not yet seen.

## 7. What this note does not claim, and what comes next

**The charge is still a placeholder.** $0.50 is the plan's assumption and the sensitivity says a dollar of error costs a third of the P&L. Confirming the charge is the first Week 9 task.

**Price impact is unmeasured.** The ladder is a price taker and section 3 says $1 of impact takes three quarters of the P&L. The live desk's first measurable is its own offers against the posted DA.

**The bound is empirical.** One and a half budgets for the 1-in-100 day and six and a half for the worst day are what five years showed, with thin tails in the forecast; they are not a guarantee, and the ratio should fall when version 2 of the model widens the tails.

**The load side rides on two years.** The development window kept it; the held-out window did not earn from it. The live desk carries it because the rule was declared before the grid ran, and that is the right order of events even when the answer looks wrong.

**Nothing leaks, on six months.** The shuffle test covers six refits, not fifty-nine, and tests the feature pipeline, not the publish-time assumptions of the store, which Week 2's audit covers.

**Frozen.** The ladder in `desk.yaml` is version 1 of the live configuration, dated 2026-12-01. Any change is version 2, declared in a note, with the window it was chosen on.

**Week 9.** Go live: a 03:30 ET job that pulls the feeds, builds the panel for the day, refits or reuses the month's model, writes `bids/YYYY-MM-DD.csv` from the frozen ladder and commits it before 05:00; an 11:00 job that records the DA results and which steps cleared; a next-day job that settles against the hourly RT; a dashboard with the growing track record; alerts when any of them fails. Done when five consecutive days have run without a hand on them and every bid commit is stamped before the close.
