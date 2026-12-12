# Contributing

ClosureImpact studies how exchange closures affect trading volume. Read the [analysis plan](docs/analysis-plan.md), [roadmap](docs/roadmap.md), and [repository rules](AGENTS.md) before changing a method or adding data.

## Local checks

```sh
uv sync --locked --all-extras
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy
uv run --no-sync pytest
```

Use a branch for each change. Include tests, keep pull requests focused on one roadmap item, and update that item when it is complete. The maintainers use squash merges.

## Research and data

Add a dated entry to the analysis plan when you change a research decision. Verify methods on synthetic data with known effects before applying them to real observations. Keep raw market data out of the repository and use synthetic fixtures in tests. Document the source and applicable terms for every new feed, and include a source link with every closure record. [Data rules and sources](docs/data.md)

Use the [Code of Conduct](CODE_OF_CONDUCT.md) for participation guidelines and the [security policy](SECURITY.md) for vulnerability reports.
