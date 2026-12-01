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
- [ ] Week 6: forecast models, version 1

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
  settle.py               virtual supply / virtual load clearing and settlement math
  ingest/nyiso.py         NYISO public feeds via gridstatus, mapped to the schema
  ingest/weather.py       Open-Meteo ERA5 actuals and "previous runs" archived forecasts
  ingest/gas.py           EIA daily Henry Hub
  cli.py                  the `desk` command
tests/                    clock, store, settlement, transforms, and point-in-time traps
bids/                     daily bid files (Week 9+), committed before 05:00 ET
notes/                    research notes A, B, C
.github/workflows/        the live pipeline, manual-trigger only until Week 9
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
```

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
