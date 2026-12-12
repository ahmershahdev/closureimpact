# ClosureImpact

Measures what a market closure does to trading. When an exchange shuts for a day nobody planned for, does the volume
move to the days around it, go elsewhere, or disappear?

## The problem

Comparing volume before and after a closure mixes the closure with everything else that happened that week. Exchanges in
Pakistan and the Gulf are a useful test: the same holiday can close them on different days, and some closures are
announced only a day or two ahead.

## Why ClosureImpact exists

ClosureImpact grew out of work on exchange calendars for the `holidays` library and MarketClock.
Calendars identify which trading sessions were lost. ClosureImpact asks whether that activity moved
to nearby days or other exchanges. The project was built for an ESoC portfolio to demonstrate
causal inference with pgmpy and uncertainty evaluation with skpro.


## What makes it different

- Separates planned closures from surprise ones by using the announcement date, not only the closing date
- Neighbouring exchanges that stayed open serve as the comparison group
- Three methods answer the same question; the report shows where they disagree
- Every estimate comes with placebo tests and a sensitivity check, and a weak result is reported as weak
- Closures come from a sourced register, with a link to the notice for each

## Status

Version 1.0.0 covers M1 through M4. M5 completes the four-market comparison software and
synthetic benchmark. The real-data study is tracked in [M6](docs/roadmap.md#m6-empirical-multi-market-study).

The first PSX case study covers the November 2022 Iqbal Day
closure. The comparison workflow uses common trading sessions across PSX, Saudi Exchange
and Dubai Financial Market. The robustness table shows failed and unavailable checks
and reports Holm-adjusted p-values. The comparisons and volume accounting are
demonstrated on simulated data and can use authorized local exports.
[PSX estimate](docs/results/psx-iqbal-day-2022.md) · [Comparison workflow](docs/comparisons.md) ·
[Robustness results](docs/robustness.md) · [Analysis plan](docs/analysis-plan.md) · [Roadmap](docs/roadmap.md)

| Milestone | Target | Result |
|---|---|---|
| M1 MVP: one exchange, one estimate | 2027-03-31 | One defensible estimate with an interval, checked on simulated data first. |
| M2 Comparison groups across exchanges | 2027-04-30 | Use markets that stayed open as the comparison. |
| M3 Robustness and uncertainty | 2027-05-31 | Find out how far each result can be trusted. |
| M4 Report, app and v1.0.0 | 2027-06-30 | Something a reader can question. |
| M5 Multi-market evidence and replication | Complete | Four-market software and synthetic benchmark ready for testing. |
| M6 Empirical multi-market study | Pending data access | Run and publish the authorized comparison. |

## Multi-market research

The panel workflow accepts authorized local data and reviewed calendars for PSX, Saudi Exchange,
DFM and QSE. The published register contains selected notices from 2022–2026.
[Prepare a market panel](docs/market-panel.md) · [Run the multi-event study](docs/multi-event-study.md)

See the [case studies](docs/case-studies.md) and [synthetic benchmark](docs/benchmark.md) for
reproducible estimates and a scoring format for other estimators.

## Build and preview the portfolio

```sh
uv run --locked --extra report python -m closureimpact.site
uv run --locked python -m http.server --bind 127.0.0.1 --directory build/site 8000
```

The one-page portfolio is available at [localhost:8000](http://127.0.0.1:8000/).
The complete report is at [localhost:8000/report/](http://127.0.0.1:8000/report/).
The site uses `https://closureimpact.ahmershah.dev/` for public canonical URLs so the same
build can be hosted there in the future.

[Run the explorer](#run-the-local-explorer) · [Limitations](docs/limitations.md) ·
[Contributing](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md)


## Run the local explorer

```sh
uv run --locked --extra app streamlit run app.py
```

Choose a simulated closure or the published PSX case. Upload an authorized `date,volume` CSV
to recompute the PSX result locally.


## Build the research report

```sh
uv run --locked --extra report python -m closureimpact.report
```

Open `build/site/report/index.html` from a local HTTP server. Add `--psx-csv /path/to/ready-market.csv`
to include figures from an authorized local file. The default report uses simulations.


## Stack

Python, pandas, pgmpy, skpro, scikit-base, statsmodels, pytest, Streamlit, Quarto or MkDocs for the report,
GitHub Actions.

## Out of scope

Price prediction, trading signals, investment advice.

## Citation

See [CITATION.cff](CITATION.cff) for the recommended software citation.

## License

MIT.
