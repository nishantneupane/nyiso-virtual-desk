# NYISO Virtual Desk

A paper-traded day-ahead virtual trading desk on NYISO, run live from this repository. Every
operating day a GitHub Actions job builds the pre-close information set from 03:15 ET, prices a
frozen ladder of virtual supply and virtual load bids at the eleven New York zones from a
quantile forecast of the real-time price, and commits the sheet before the 05:00 close. A second
job records what cleared and settles it on the hourly real-time price net of NYISO's charge. The
dashboard, the research and the backtest are all built from public data with no account or key,
and a stranger can take a fresh clone to a backtest on the last three months in one command.

**Live record:** [`live/README.md`](live/README.md), rebuilt by the results job. Switched on
2 December 2026. **Research:** three notes, A on the day-ahead premium, B on the virtual market
seen from outside, C on what CHPE did to Zone J, under [`notes/`](notes/). **Reproduce:**
`make reproduce`, section 8.

---

## 1. Thesis

Every New York zone pays a day-ahead premium in the typical hour and takes it back in the tails.
The median hourly spread between the day-ahead and real-time price is positive in every zone and
every year since 2021, between $1 and $7 per MWh, and day-ahead wins 54% to 68% of hours. The
mean is another matter: the top 1% of hours carry swings of $150 to $2,900 per MWh, flip the
annual mean negative in the downstate zones about every other year, and a trader who sold
day-ahead at New York City every hour since 2021 lost about $32,000 per MW
([note A](notes/A-day-ahead-premium-2021-2026.md)).

A virtual transaction is the instrument that trades this spread without owning anything: virtual
supply sells day-ahead and buys back real-time, virtual load the reverse, cleared against the
day-ahead price and settled on the hourly real-time price, with a charge per cleared MWh. The
desk's thesis is that a calibrated quantile forecast of tomorrow's real-time price, issued from
what is public before 05:00, can sell the premium in the hours it is likely to be paid and stand
aside, or buy, in the hours the tail is likely to arrive. Whether that is an edge or a short
position in winter tail risk is the question the backtest, the risk note and the live record are
there to answer.

## 2. Market and data

NYISO closes its day-ahead market at 05:00 ET on the day before, posts results mid-morning and
settles virtuals on the hourly integrated real-time zonal price. Everything the desk reads is
public: zonal prices with their energy, congestion and loss components; load forecast vintages;
behind-the-meter solar; actual load; limiting constraints and interface flows; ancillary prices;
fuel mix; the scheduled virtual load and supply by zone that NYISO posts with the results; and
Open-Meteo's archived weather forecasts. The store holds January 2021 to date, 2.4 GB in DuckDB,
with every row stamped with the time it became public.

The one rule that everything else depends on is the point-in-time rule: a feature exists for an
operating day only if it was public before 05:00 on the day before. `pit.build_information_set`
builds that set for any day, every feature row carries the publish time that justified it, and
`audit()` raises if any row is later than the cutoff. The operating day's own day-ahead price is
never a feature; it is the clearing test. The assumptions behind the publish times are in
section 10.

## 3. Evidence

**The premium is where congestion is, and so is the money (notes A and B).** The virtual market
reconstructed from NYISO's two public files reproduces the market monitor's annual virtual
trading table to the dollar: in 2025, 1,328 MW of virtual supply earned $1.26 per MWh and 1,052 MW
of virtual load earned $3.38, and the money came in the tails, by virtual load in the spike
months and by virtual supply in the one month day-ahead overshot, January 2026. The standing
positions sit where congestion is: 325 MW of virtual supply in the Hudson Valley, 270 MW of
virtual load in New York City, a West position that grew from 64 to 497 MW as that zone's
real-time discount deepened. Convergence has not improved since 2021.

**The forecast beats honest baselines out of sample ([W6](notes/W6-forecast-models-v1.md)).** A
LightGBM quantile model with parameters fixed before the first run, refit on the first of each
month from January 2022 on all earlier data and never shown the month it predicts, beats all
four baselines on every zone and in 56 of 59 months. Against the strongest, yesterday's day-ahead
curve with its own error distribution, the pinball loss is 18 to 22% lower. The median is
honest, undercut 51% of the time. The tails are not: the 90% band holds 82% of outcomes.

**A fixed ladder on those quantiles earns, and the earnings are concentrated
([W7](notes/W7-bid-logic-and-simulator.md)).** Nine numbers fixed before the run: virtual supply
offered at the 60th, 75th and 90th quantiles plus the charge, virtual load bid at the 40th, 25th
and 10th minus it, each step sized by a CVaR(95%) budget and capped. Over 1,795 days from January
2022 to November 2026 the ladder nets $1.30 per cleared MWh after a $0.50 charge, Sharpe 1.1,
hit rate 57%, maximum drawdown $485 thousand, worst day −$238 thousand. The best 1% of days carry
97% of the P&L and January 2026 alone 59%. Virtual supply is where the money is; virtual load
barely covers its charges, because the day-ahead price that lets a load bid clear knows
something the 05:00 forecast does not.

![Cumulative P&L of the reference ladder, 2022 to 2026](notes/figures/W7-1-cumulative-pnl.png)

**The line into the city did not change the city's premium
([note C](notes/C-chpe-first-year.md)).** The Champlain Hudson Power Express delivered 1.33 TWh
into Zone J in its first seven months, a 21% capacity factor, scheduled like an evening peaker
and out for eighteen days in July. Zone J's real-time congestion component was higher after the
line at the same city load in four load bins of five and unchanged in the top one; the city's
premium over Zone G fell only because July 2025 had the heat; the upstate basis widened. What
the line did do was take the city's own 138 kV constraints out of the day-ahead solution most
of the time. The congestion dollars were never there; they are in the Hudson Valley on a few hot
afternoons, in both summers, where a line that lands in Queens does nothing.

![Zone J at matched city load, before and after CHPE](notes/figures/C4-load-matched.png)

## 4. The desk

**The ladder.** The live ladder keeps Week 7's six price levels and moves the sizing to a $100
CVaR budget per step with a 10 MW cap and a 1 MW floor. It was chosen on January 2022 to
December 2023 from twenty-four candidates by a rule written before the grid ran, the highest
Sharpe among ladders clearing at least 300 MWh a day, and frozen in [`desk.yaml`](desk.yaml) on
1 December 2026. On the held-out window, January 2024 to November 2026, it earns $0.88 per MWh at
a Sharpe of 1.5 with half the Week 7 drawdown, and every year and every season is positive
([W8](notes/W8-risk-and-robustness.md)). Any change to it is version 2, declared in a note.

**The information set.** The bids job pulls a 45-day window of the nine feeds the panel reads
into a small store on the runner, builds the day's rows under the same cutoff rules as the
backtest, and predicts with the month's model. The model is refit locally on the first of each
month on the full store and committed under `models/`; the daily job never trains.

**The record.** The results job records which steps cleared against the posted day-ahead price
and how far in the money, settles the day before on the hourly real-time price, rebuilds the
dashboard and writes a desk note for every completed Monday-to-Sunday week under
`notes/weekly/`. Every run is a row in `live/runs.csv`. A late sheet, a stand-down, a failed job
or an overdue refit opens a GitHub issue. The charge is settled at NYISO's Rate Schedule 1 rate
on virtual transactions, $0.1333 per cleared MWh in the 2024 posting, with the ladder's $0.50
assumption shown beside it.

## 5. Risk

The money is winter money. December to February earns $4.41 per MWh at a Sharpe of 1.8 on the
winter calendar; summer earns $0.24. Winter Storm Elliott's four days cost $109 thousand, 3.5%
of the total, because the CVaR sizing had already cut the steps to a quarter of their size. The
desk is a seller of tail risk that has kept 27 cents of each premium dollar.

The forecast's own CVaR bounded the daily loss on 98.4% of days; the 1-in-100 day was one and a
half times the mean daily budget and the worst day six and a half. A desk that must keep its
worst day under a figure should budget a seventh of it. Each quarter dollar of charge costs
about $0.17 per MWh and a fifth of a Sharpe point; a dollar of price impact on the clearing
price would take three quarters of the P&L. Refit on a shuffled target, the model collapses to
a climatology and loses to the seasonal and day-ahead baselines, so the pipeline does not leak
the outcome.

**Luck, and the premium ([W12](notes/W12-alpha-and-significance.md)).** On the held-out window
the ladder's mean daily P&L is positive at a one-sided p of 0.016 by a bootstrap over whole
months, and 0.05 without January 2026, which made 57% of the money. Against a benchmark that
sells 1 MW of virtual supply in every zone and hour with no forecast, the ladder keeps 29% of the
premium exposure a blind seller of its volume would carry and earns $330 thousand a year the
exposure does not explain, t of 2.5, p of 0.009; the blind seller at the desk's volume made about
the same money with four times the drawdown. The test was specified after the result was known,
and the live record, eight days on 15 December, cannot yet say anything either way.

![Twenty-four ladders on the development window and held out](notes/figures/W8-4-grid.png)

## 6. Live results

The dashboard at [`live/README.md`](live/README.md) is the record: operating days with a sheet,
settled days, P&L net of charges at the actual rate and at the ladder's assumed rate, the clean
day streak the plan asks for (a run no hand started, from GitHub's cron or an outside
scheduler, whose sheet finished before the 05:00 close), the
90% band's coverage and the median's error on the live days, and clearing distance against the
posted day-ahead price. The weekly notes under `notes/weekly/` read each week against the Week 8
regime table. Nothing on either page is edited by hand.

## 7. What I got wrong, and what is open

- **The charge.** The plan assumed $0.50 per cleared MWh. NYISO's Rate Schedule 1 charge on
  virtual transactions was $0.1066 in 2023 and $0.1333 in 2024, so the backtest understates the
  P&L by about $0.37 per MWh on the same cleared set. The ladder still prices with $0.50, which
  is conservative, and the dashboard shows both.
- **The tails.** The 90% band holds 82% of outcomes. The ladder's CVaR sizing inherits the thin
  tails, which is why the worst day runs to six budgets. Version 2 of the model should widen or
  conformally scale the band before the tail bound is leaned on.
- **The morning.** A sheet built at 03:30 sees one hour less of the real-time morning than the
  backtest's 05:00 cutoff allowed. The live features are slightly noisier than the simulation's.
- **Concentration.** Eighteen days carry 97% of the backtest's P&L. The live desk will be judged
  on months that may contain none of them.
- **Gas.** The store has no gas price (the EIA key is optional and was not set), and the 2023
  misses point at it. A gas-level regime feature is the first version 2 candidate.
- **The first days.** GitHub's scheduler never ran the bids job inside its window on 3 or
  4 December 2026, so operating days 4 and 5 December have no sheet. It did run a slot outside
  the window, and a results slot seven hours early, so the crons were registered and the busy
  :30 minutes were being dropped. The bids cron now fires every twenty minutes at odd minutes
  from 07:00 to 10:00 UTC; the job's own gate makes the extra slots harmless. GitHub's scheduler
  then kept firing hours late, so since 6 December an outside scheduler also dispatches both
  jobs, bids at 03:20 and 04:05 ET and results at 11:20 and 12:40 ET, through the API with a
  token that can do nothing else (`.github/workflows/README.md`); such runs count as
  unattended. The record starts when the first sheet lands, and the lost days stay on this list.
- **One summer.** Note C compares one summer with the line against one without, and Hydro-Québec
  chooses the hours the line runs. Its first winter is the test the note cannot run.

## 8. Reproduce

Requirements: Python 3.12 and [uv](https://docs.astral.sh/uv/). No account, no key.

```bash
git clone https://github.com/nishantneupane/nyiso-virtual-desk.git && cd nyiso-virtual-desk
make sync          # uv sync --all-extras --group dev
make test          # 77 tests, in memory, under a minute
make reproduce     # about twenty minutes: feeds, panel, models, ladder, comparison
```

`make reproduce` pulls twelve complete months of hourly feeds into the store, builds the
point-in-time panel, fits the own-load and quantile price models for each of the last three
months on the rows before it, prices the frozen ladder, clears it against the day-ahead price,
settles it on real time and prints the result beside the full run's figures for the same months
(`notes/figures/W11-reference.csv`). Nothing is tuned and nothing is skipped; the one difference
from the full run is that each month's model sees under a year of history instead of up to five,
and the comparison isolates that difference. On 4 December 2026 a fresh run took sixteen
minutes on a laptop, fourteen of them pulling the feeds. Files land under `data/reproduce/`.

The full path is the one the notes were written from:

```bash
uv run desk backfill --start 2021-01-01          # hourly feeds 2021 to date (an afternoon)
uv run desk backfill --start 2021-01-01 --rt5    # plus 5-minute prices, flows and RT constraints (large)
uv run desk model build && uv run desk model load && uv run desk model price   # panel, walk-forward (about 80 minutes)
uv run desk model evaluate && uv run desk sim backtest && uv run desk sim risk # W6, W7, W8 tables and figures
uv run desk research dart|virtuals|congestion|chpe                               # notes A, B, W4, C
```

## 9. Layout

```
desk.yaml                 market clock, zones, weather stations, publish-time assumptions, the frozen ladder, the live block
src/nyiso_desk/
  config.py clock.py      settings from desk.yaml and .env; Eastern wall clock, DST-safe hour grid, DA close
  schema.py store.py      DuckDB tables, every feed table with publish_time; upserts on primary keys
  pit.py                  build_information_set(): what was knowable before the close, plus audit()
  settle.py               one virtual transaction: clearing, settlement, hourly integration of 5-minute RT
  ingest/                 NYISO via gridstatus, the P-59 and P-30 reports, Open-Meteo, EIA; backfill.py runs them all
  model/                  features.py the point-in-time panel; baselines.py; lgbm.py the walk-forward; evaluate.py
  sim/                    ladder.py quantiles to bids and CVaR sizing; backtest.py clearing, settlement, scores; risk.py; alpha.py
  live/                   models.py the month's boosters; feeds.py the 45-day store; desk.py the two jobs; dashboard.py; weekly.py
  research/               dart.py (A), congestion.py (W4), virtuals.py (B), chpe.py (C)
  reproduce.py            `desk reproduce`: the short-window pipeline and its comparison to the full run
  cli.py                  the `desk` command
tests/                    87 tests: clock, store, settlement, point-in-time traps, models, simulator, risk, live desk, weekly notes, CHPE, reproduce
bids/                     one sheet per operating day, committed by the bids job before 05:00 ET
live/                     forecasts, results, settled P&L, feeds, runs.csv, the dashboard
models/                   the live model by month (gzipped LightGBM text and a manifest)
notes/                    research notes A, B, C; build notes W4 to W9 and W12; notes/weekly/ the desk's weeks; figures/
.github/workflows/        live-bids (03:15 to 04:50 ET), live-results (11:30 ET), tests
```

Commands by area:

```bash
uv run desk research dart | virtuals | chpe      # notes A, B, C tables and figures into notes/figures
uv run desk research congestion --days 2026-07-01,2026-01-20 ; uv run desk research day --day 2026-07-01
uv run desk model build | load | price | evaluate | leakage
uv run desk sim backtest | bids --day 2026-07-01 | risk | alpha
uv run desk live train --month 2026-12 | bids --dry-run --force | results --dry-run --force | status | dashboard | weekly
uv run desk reproduce [--months 12 --test-months 3]   # section 8; --write-reference rebuilds the full-run table
make lint typecheck test                               # ruff, mypy, pytest
```

## 10. The point-in-time rule, in detail

`build_information_set(store, day)` returns features and outcomes for an operating day using
the cutoff `clock.da_close(day)`, 05:00 ET on the day before. Forecasts resolve to the latest
vintage that existed before the cutoff. Publish-time assumptions for feeds that carry no
timestamp live in `desk.yaml` and are conservative on purpose:

| Feed | Assumed public at | Why |
|---|---|---|
| DA zonal prices, DA constraints, DA ancillary prices | 11:00 ET on D-1 | results are posted mid-morning; nothing earlier is assumed |
| RT 5-minute prices, flows, constraints | interval end + 5 min | posting latency |
| RT hourly prices | interval end + 15 min | integrated after the hour |
| Actual zonal load, fuel mix | interval end + 10 min | near real time |
| Load forecast, BTM solar forecast, outage forecast | the publish time in NYISO's file | real publish time |
| Weather archived forecasts | interval − N days + 6 h | Open-Meteo previous-day-N run plus a latency; with an 05:00 close only lead 2 qualifies |
| Weather actuals | interval end + 5 days | ERA5 availability |
| EIA Henry Hub daily | trade date + 7 days | EIA refreshes the daily series weekly |

Open-Meteo dates are UTC; the `desk` commands pad the end date by one day so an Eastern operating
day is fully covered.

## 11. Build log

The project followed a twelve-week plan, one note per week, each note written before the next
week's work began and never edited after.

- [x] Weeks 1 and 2: schema, clock, point-in-time information set with a leakage audit, ingestion, backfill 2021 to date with the audit passing on all 2,157 days
- [x] Week 3: note A, the day-ahead premium by zone (`notes/A-day-ahead-premium-2021-2026.md`)
- [x] Week 4: fundamentals and congestion, with 5-minute flows and RT constraints (`notes/W4-fundamentals-and-congestion.md`)
- [x] Week 5: note B, the virtual market from the outside (`notes/B-virtual-market-from-outside.md`)
- [x] Week 6: forecast models version 1 (`notes/W6-forecast-models-v1.md`)
- [x] Week 7: bid logic and the simulator (`notes/W7-bid-logic-and-simulator.md`)
- [x] Week 8: risk and robustness, the live ladder frozen (`notes/W8-risk-and-robustness.md`)
- [x] Week 9: the live desk on GitHub Actions (`notes/W9-live-desk.md`, `live/README.md`)
- [x] Week 10: note C, CHPE's first year (`notes/C-chpe-first-year.md`); weekly desk notes from the live files (`notes/weekly/`)
- [x] Week 11: this memo, the ten-slide deck (`notes/deck/`), `make reproduce`, mypy clean
- [x] Week 12: significance and alpha, the ladder against selling the premium blind (`notes/W12-alpha-and-significance.md`)
- [x] Live: five clean consecutive days (10 December 2026); the first weekly note landed on 14 December (`notes/weekly/`)
- [ ] Live: eight or more weeks of record, with the dashboard's Sharpe from day ten
- [ ] Phase 2: the Zone J congestion desk, paired virtuals against the TCC auction (plan, section 7)
