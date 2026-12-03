.PHONY: sync test lint smoke coverage backfill train-month live-dry-run research-chpe weekly

sync:
	uv sync --all-extras --group dev

test:
	uv run pytest

lint:
	uv run ruff check src tests && uv run ruff format --check src tests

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
