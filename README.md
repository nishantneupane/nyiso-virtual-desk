# NYISO Virtual Desk

A paper-traded day-ahead virtual trading desk on NYISO: virtual supply and virtual load bids at
the eleven New York load zones, decided before the 05:00 ET bid deadline from a point-in-time
information set, settled against real-time zonal prices net of charges, and (from Week 9) run
live every day with bids committed to this repository before the market closes.

Every data source is public. No account, no key, no approval: NYISO publishes its full market
history on an open server, Open-Meteo serves archived weather forecasts without a key, and the
one optional key (EIA, for Henry Hub) is issued instantly.

This README will become the trading memo. For now it documents the data layer (Weeks 1 and 2 of
the plan in `../NYISO-Virtual-Desk-Project-Plan.md`).

## Status

- [x] Project skeleton, DuckDB schema, idempotent upserts
- [x] Market clock from config (Eastern time, 05:00 close, 23/25-hour DST days), with tests
- [x] Point-in-time information set with a leakage audit, tested against deliberate traps
- [x] Ingestion: NYISO (prices, load forecast vintages, BTM solar, actual load, constraints, flows, ancillary prices, outages, fuel mix), Open-Meteo, EIA
- [x] Settlement mechanics for virtual supply / virtual load with charges
- [x] Backfill 2021 to date, leakage audit passing on all 2,157 days
- [x] Week 3: research note A, the day-ahead premium by zone (`notes/A-day-ahead-premium-2021-2026.md`)
- [x] Week 4: fundamentals and congestion, with 5-minute flows and RT constraints backfilled (`notes/W4-fundamentals-and-congestion.md`)
- [x] Week 5: the virtual market from the outside, research note B (`notes/B-virtual-market-from-outside.md`)
- [x] Week 6: forecast models, version 1: point-in-time feature panel, four baselines, own zonal load forecast, walk-forward LightGBM quantiles (`notes/W6-forecast-models-v1.md`)
- [x] Week 7: bid logic and the simulator: quantile ladder, CVaR sizing, clearing and settlement, walk-forward paper P&L (`notes/W7-bid-logic-and-simulator.md`)
- [x] Week 8: risk and robustness: regimes, charge and clearing sensitivity, the tail-risk bound, a shuffle-the-target leakage test, the live ladder frozen on 2022-2023 (`notes/W8-risk-and-robustness.md`)
- [x] Week 9: the live desk: GitHub Actions bid at 03:30 ET from the frozen ladder and the month's committed model, record the day-ahead results at 11:30, settle the day before on the hourly RT; dashboard, run log and alerts (`live/README.md`, `notes/W9-live-desk.md`); the plan's five clean consecutive days are counted on the dashboard
- [x] Week 10: research note C, CHPE's first year: what 1,250 MW into Zone J did and did not do (`notes/C-chpe-first-year.md`); weekly desk notes written from the live files by the results job (`notes/weekly/`)
- [ ] Live: the first two weekly desk notes land on 2026-12-14 and 2026-12-21; the plan's five clean consecutive days are counted on the dashboard

## Setup

```bash
uv sync --all-extras --group dev
uv run pytest
uv run desk smoke
```

Optional: copy `.env.example` to `.env` and add a free EIA key for Henry Hub.

## Layout

```
desk.yaml                 market clock, zones, weather stations, publish-time assumptions
src/nyiso_desk/
  config.py               settings loaded from desk.yaml and .env
  clock.py                Eastern wall clock, DST-safe hour grid, DA close and results times
  schema.py               DuckDB tables; every feed table carries publish_time
  store.py                DuckDB store with INSERT OR REPLACE upserts on primary keys
  pit.py                  build_information_set(): what was knowable before the close, plus audit()
  settle.py               one virtual transaction: clearing, settlement, hourly integration of 5-minute RT
  model/features.py       the point-in-time feature panel: one row per day, hour, zone (Week 6)
  model/baselines.py      persistence, last week, seasonal mean, yesterday's DA, each with trailing-error quantiles
  model/lgbm.py           monthly walk-forward LightGBM: quantile price model and the load model
  model/evaluate.py       pinball loss, coverage, reliability, skill tables and figures
  sim/ladder.py           quantiles to stepped virtual supply and load curves, CVaR sizing (Week 7)
  sim/backtest.py         clearing against DA, settlement on RT, charges, P&L scores and attribution
  sim/risk.py             regimes, sensitivities, the CVaR tail bound, the configuration grid (Week 8)
  live/models.py          the month's boosters: monthly local refit, gzipped text, manifest, daily load (Week 9)
  live/feeds.py           a rolling 45-day store of the feeds the panel reads, pulled fresh on the runner
  live/desk.py            the bids job, the results job, settlement, run records
  live/dashboard.py       the track record, figures and live/README.md from the committed files
  live/weekly.py          the weekly desk note, one per Monday-to-Sunday week, from the same files (Week 10)
  research/chpe.py        note C: the line's schedule and outages, Zone J before and after, interfaces, constraints
  ingest/nyiso.py         NYISO public feeds via gridstatus, mapped to the schema
  ingest/weather.py       Open-Meteo ERA5 actuals and "previous runs" archived forecasts
  ingest/gas.py           EIA daily Henry Hub
  cli.py                  the `desk` command
tests/                    clock, store, settlement, transforms, point-in-time traps, simulator, risk, live desk
bids/                     one sheet per operating day, committed by the bids job before 05:00 ET
live/                     the live desk's records: forecasts, results, settled P&L, feeds, runs, the dashboard
models/                   the live model by month (gzipped LightGBM text and a manifest), from `desk live train`
notes/                    research notes A, B, C, the weekly write-ups W4 to W9, and notes/weekly/ (the desk's weeks)
.github/workflows/        live-bids (03:30 ET), live-results (11:30 ET), tests
```

## The point-in-time rule

`build_information_set(store, day)` returns features and outcomes for an operating day using
the cutoff `clock.da_close(day)`, which is 05:00 ET on the day before. Every feature row carries
the publish_time that justified it, and `audit()` raises `LeakageError` if any row is later than
the cutoff. Forecasts resolve to the latest vintage that existed before the cutoff. The operating
day's own DA price is never a feature; it is the clearing test.

Publish-time assumptions live in `desk.yaml`:

| Feed | Assumed public at | Why |
|---|---|---|
| DA zonal prices, DA constraints, DA ancillary prices | 11:00 ET on D-1 | results are posted mid-morning; nothing earlier is assumed |
| RT 5-minute prices, flows, constraints | interval end + 5 min | posting latency |
| RT hourly prices | interval end + 15 min | integrated after the hour |
| Actual zonal load, fuel mix | interval end + 10 min | near real time |
| Load forecast, BTM solar forecast, outage forecast | the publish time in NYISO's file | real publish time |
| Weather archived forecasts | interval − N days + 6 h | Open-Meteo previous-day-N run plus a conservative latency; with an 05:00 close only lead 2 qualifies |
| Weather actuals | interval end + 5 days | ERA5 availability |
| EIA Henry Hub daily | trade date + 7 days | EIA refreshes the daily series weekly |

Open-Meteo dates are UTC; the `desk` commands pad the end date by one day so an Eastern operating day is fully covered.

## Research

```bash
uv run desk research dart      # note A tables (CSV) and figures into notes/figures
uv run desk research congestion --days 2026-07-01,2026-01-20   # Week 4 tables, figures and narrated days
uv run desk research day --day 2026-07-01                      # one operating day: prices, what bound, flows vs limits, load miss
uv run desk research virtuals                                  # note B: scheduled virtuals by zone/hour, gross P&L, convergence, monitor check
uv run desk research chpe                                      # note C: CHPE's schedule and outages, Zone J before and after, C-*.csv and C1-C5 figures
```

## Week-6 models

```bash
uv run desk model build        # feature panel for 2021-2026 into data/model/panel.parquet, cross-checked against pit
uv run desk model load         # walk-forward own zonal load forecast from archived weather (monthly refits, 2022-2026)
uv run desk model price        # walk-forward LightGBM quantiles q05..q95 of hourly RT LBMP by zone (about 80 minutes)
uv run desk model evaluate     # scores against the four baselines; W6-*.csv and figures into notes/figures
```

Every feature in the panel was public before 05:00 ET on the day before (the rules are in the
module docstring of `model/features.py`), models are refit on the first of each month on all
earlier data, and hyperparameters were fixed before the first run. Monthly predictions are cached
under `data/model/` so an interrupted run resumes.

Version 1 beats all four baselines on every zone and in 56 of 59 months out of sample
(pinball 5.8 against 7.3 for yesterday's DA price); the median is centred but the 90% band
holds 82% of outcomes, so the tails are not yet honest. Details and figures are in the note.

## Week-7 simulator

```bash
uv run desk sim backtest                 # ladder from the quantiles, cleared against DA, settled on RT; W7-* tables and figures
uv run desk sim bids --day 2026-07-01    # the bid sheet for one day: zone, hour, side, level, price, mw
```

The ladder offers virtual supply at the 60, 75 and 90% quantiles plus the charge and bids virtual
load at the 40, 25 and 10% quantiles minus it, sized by a $250 CVaR(95%) budget per step and capped
at 5 MW; every number was fixed before the first run (`sim/ladder.py`). Over 2022 to November 2026
the ladder nets $1.30 per cleared MWh after a $0.50/MWh charge with a Sharpe of 1.1, but 97% of the
P&L sits in the best 1% of days and the hours outside the forecast band give back more than the
total. Details are in the note.

## Week-8 risk

```bash
uv run desk sim risk                     # regimes, charge and clearing sensitivity, tail bound, 24-ladder grid; W8-* tables and figures
uv run desk model leakage                # refits six months with the training target shuffled; skill must vanish
```

Winter earns $4.41 per MWh and summer $0.24; Elliott's four days cost $109k; a dollar of price
impact would take three quarters of the P&L; the forecast's own CVaR bounded the daily loss on 98%
of days and the worst day was six budgets. The live ladder in `desk.yaml` was chosen on 2022-2023
from 24 candidates (CVaR-governed sizing: $100 budget, 10 MW cap) and on the held-out 2024 to
November 2026 window earns $0.88 per MWh at a Sharpe of 1.5 with half the Week 7 drawdown.
Refit on a shuffled target, the model collapses to a climatology and loses to the seasonal
and DA baselines, so the feature pipeline does not leak the outcome (`W8-leakage.csv`).

## Week-9 live desk

```bash
uv run desk live train --month 2026-12     # monthly, locally: fit the month's model on the full panel, then commit models/2026-12
uv run desk live bids --dry-run --force    # what the 03:30 job does, written under data/live/dry-run
uv run desk live results --dry-run --force # what the 11:30 job does
uv run desk live status                    # the track record and the clean-day streak from the committed files
uv run desk live dashboard                 # rebuild live/README.md and its figures
uv run desk live weekly                    # write notes/weekly/YYYY-MM-DD.md for every complete week (the results job does this on Mondays)
```

Three GitHub Actions workflows run the desk without a hand on it. `live-bids` fires at 03:30 ET on
the day before the operating day: it pulls a 45-day window of the nine feeds the panel reads into
a small store on the runner, builds the day's panel under the same 05:00 cutoff rules as the
backtest, predicts with the month's committed model, prices the frozen ladder and commits
`bids/YYYY-MM-DD.csv` before the close. `live-results` fires at 11:30 ET: it records which steps
cleared against the posted day-ahead price and how far in the money, settles the day before on
the hourly integrated real-time price, rebuilds the dashboard, and refreshes the weekly desk
notes in `notes/weekly/` (Week 10: one per Monday-to-Sunday week, a deterministic function of
the committed files, so a late settlement updates the week it belongs to). Every run is a row in
`live/runs.csv`; a late sheet, a stand-down, a failed job or an overdue refit opens a GitHub
issue. The charge is settled at NYISO's Rate Schedule 1 rate on virtual transactions, $0.1333
per cleared MWh in the 2024 posting, with the ladder's $0.50 assumption shown beside it.
The model is refit on the first of each month on this machine (the full panel is 570,000 rows
from a 2.4 GB store) and committed; the daily job never trains. Details are in the note.

## Week-2 backfill

```bash
uv run desk backfill --start 2021-01-01          # hourly prices, forecasts, load, constraints, AS, outages, fuel mix, weather
uv run desk backfill --start 2021-01-01 --rt5    # add 5-minute prices, flows and RT constraints once the rest is complete
uv run desk ingest virtuals --start 2021-01-01 --end 2026-12-01   # scheduled virtual load/supply by zone (P-59) and DAM totals (P-30)
uv run desk coverage
uv run desk pit --day 2026-07-15                 # information set + leakage audit for one day
```

## Week 2 is done when

One call returns the full pre-05:00 information set and the realized outcome for any
(date, hour, zone), the leakage audit passes on every day in the backfill, and the DST tests pass.

## Trading memo (to be written)

Thesis. Market. Edge hypotheses. Evidence. Risk. Live results. What I got wrong.
