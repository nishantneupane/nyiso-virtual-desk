.PHONY: sync test lint typecheck reproduce smoke coverage backfill train-month live-dry-run research-chpe weekly

sync:
	uv sync --all-extras --group dev

test:
	uv run pytest

lint:
	uv run ruff check src tests && uv run ruff format --check src tests

typecheck:
	uv run mypy src --ignore-missing-imports

# Week 11: a fresh clone to a backtest on the last three months in under half an hour.
# Pulls twelve months of hourly feeds, builds the panel, fits the models month by month,
# prices the frozen ladder and prints the result beside the full run's figures.
reproduce:
	uv run desk reproduce

smoke:
	uv run desk smoke

coverage:
	uv run desk coverage

# Week-2 backfill. Add --rt5 once the hourly tables are complete; 5-minute data is large.
backfill:
	uv run desk backfill --start 2021-01-01

# Week-9 live desk: the monthly refit (then commit models/), and a local dry run of the bids job.
train-month:
	uv run desk live train --month $(shell date +%Y-%m)

live-dry-run:
	uv run desk live bids --dry-run --force

research-chpe:
	uv run desk research chpe

weekly:
	uv run desk live weekly
