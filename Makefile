.PHONY: sync test lint smoke coverage backfill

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
