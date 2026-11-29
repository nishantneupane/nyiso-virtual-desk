# PJM Virtual Desk

A paper-traded day-ahead virtual trading desk on PJM: INC offers and DEC bids at the hubs and
the Pennsylvania zones, decided before the 10:30 ET close from a point-in-time information set,
settled against real-time LMPs net of uplift, and (from Week 9) run live every day with bids
committed to this repository before the market closes.

This README will become the trading memo. For now it documents the data layer (Weeks 1 and 2 of
the plan in `../PJM-Virtual-Desk-Project-Plan.md`).

## Status

- [x] Project skeleton, DuckDB schema, idempotent upserts
- [x] PJM time conventions (EPT, hour-beginning grid, 23/25-hour DST days) with tests
- [x] Point-in-time information set with a leakage audit, tested against deliberate traps
- [x] Ingestion: PJM (via gridstatus / Data Miner 2), Open-Meteo actuals and archived forecasts, EIA Henry Hub
- [x] Settlement mechanics for INC/DEC with uplift
- [ ] Backfill 2021 to date (needs your PJM API key)
- [ ] Week 3: DART study and research note A

## Setup

```bash
uv sync --all-extras --group dev
cp .env.example .env        # then paste your keys
uv run pytest
uv run desk smoke
```

Keys, both free:

- **PJM Data Miner 2**: create a PJM Tools account, open Data Miner 2, and generate an API
  (subscription) key. Put it in `.env` as `PJM_API_KEY`. Non-members are rate-limited and the API
  is flaky; the ingestors chunk by month and resume.
- **EIA**: https://www.eia.gov/opendata/register.php, as `EIA_API_KEY`. Optional; used for Henry Hub.

## Data-use rule

PJM's Data Miner terms prohibit redistributing its data without PJM membership. Everything under
`data/` is git-ignored and stays on your machine. This repository publishes code, your own bids,
your P&L and summary charts, never raw PJM pulls. Say so in the memo; it is a signal that you
know the market's rules.

## Layout

```
desk.yaml                 nodes, weather stations, publish-time assumptions (edit here, not in code)
src/pjm_desk/
  config.py               settings loaded from desk.yaml and .env
  clock.py                EPT wall clock, DST-safe hour grid, DA close and results times
  schema.py               DuckDB tables; every feed table carries publish_time
  store.py                DuckDB store with INSERT OR REPLACE upserts on primary keys
  pit.py                  build_information_set(): what was knowable before the close, plus audit()
  settle.py               INC/DEC clearing and settlement math
  ingest/pjm.py           Data Miner feeds via gridstatus, mapped to the schema
  ingest/weather.py       Open-Meteo ERA5 actuals and "previous runs" archived forecasts
  ingest/gas.py           EIA daily Henry Hub
  cli.py                  the `desk` command
tests/                    clock, store, settlement, transforms, and point-in-time traps
bids/                     daily bid files (Week 9+), committed before 10:30 ET
notes/                    research notes A, B, C
.github/workflows/        the live pipeline, manual-trigger only until Week 9
```

## The point-in-time rule

`build_information_set(store, day)` returns features and outcomes for an operating day using
the cutoff `clock.da_close(day)` = 10:30 ET on the day before. Every feature row carries the
publish_time that justified it, and `audit()` raises `LeakageError` if any row is later than the
cutoff. Forecasts are resolved to the latest vintage that existed before the cutoff. The
operating day's own DA price is never a feature; it is the clearing test.

Publish-time assumptions for feeds without a real publish stamp live in `desk.yaml`:

| Feed | Assumed public at | Why |
|---|---|---|
| DA LMPs, DA constraints | 13:30 ET on D-1 | PJM targets results by 13:30 ET; nothing earlier is assumed |
| RT 5-minute LMPs and constraints | interval end + 5 min | posting latency |
| RT hourly LMPs | interval end + 15 min | integrated after the hour |
| Metered hourly load | interval end + 2 days | preliminary posting lag |
| Generation outages | 06:00 ET on the execution day | PJM's own stamp, carried by gridstatus |
| Load, wind, solar forecasts | PJM's evaluated-at stamp | real publish time |
| Weather archived forecasts | interval - N days + 6 h | Open-Meteo previous-day-N run plus a conservative model latency |
| Weather actuals | interval end + 5 days | ERA5 availability |

Open-Meteo dates are UTC; the `desk` commands pad the end date by one day so an Eastern operating day is fully covered.
| EIA Henry Hub daily | trade date + 7 days | EIA refreshes the daily series weekly |
| Cleared INC/DEC/UTC daily MW | day + 8 days | weekly file |
| Hourly INC/DEC bids | day + 125 days | four-month posting lag |
| Hourly demand bids | day + 185 days | six-month posting lag |

Change an assumption and the audit, the backtest and the live desk all move together.

## Week-2 backfill

```bash
uv run desk backfill --start 2021-01-01          # hourly tables, forecasts, outages, constraints, weather, gas
uv run desk backfill --start 2021-01-01 --rt5    # add 5-minute RT LMPs once the rest is complete
uv run desk ingest renewables                    # PJM keeps only ~30 days of wind/solar forecast vintages: run daily
uv run desk coverage
uv run desk pit --day 2026-07-15                 # information set + leakage audit for one day
```

Lagged study data (not features):

```bash
uv run desk ingest inc-dec --start 2024-01-01 --end 2026-07-01
uv run desk ingest demand-bids --start 2024-01-01 --end 2026-05-01
uv run desk ingest virtuals --start 2021-01-01 --end 2026-11-01
```

## Week 2 is done when

One call returns the full pre-10:30 information set and the realized outcome for any
(date, hour, node), the leakage audit passes on every day in the backfill, and the DST tests pass.
The first two need the backfill; the third passes now.

## Trading memo (to be written)

Thesis. Market. Edge hypotheses. Evidence. Risk. Live results. What I got wrong. Data-use policy.
