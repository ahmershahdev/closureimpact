<p align="center">
  <img src="app_assets/logo.png" alt="ClosureImpact logo" width="112">
</p>

<h1 align="center">ClosureImpact</h1>

<p align="center">
  <a href="https://ahmershah.dev/">Maintainer website</a> ·
  <a href="mailto:support@ahmershah.dev">Project support</a> ·
  <a href="https://github.com/ahmershahdev/closureimpact/wiki">Project wiki</a> ·
  <a href="LICENSE">MIT License</a>
</p>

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

Version 1.1.0 includes the redesigned research report, four-market synthetic benchmark,
and verified local Docker preview. [GitHub releases](https://github.com/ahmershahdev/closureimpact/releases)

Version 1.0.0 covers M1 through M4. M5 completes the four-market comparison software and
synthetic benchmark. The multi-year empirical study was deferred at project close because
licensed historical volume data and publication permission were unavailable.
[Study decision](https://github.com/ahmershahdev/closureimpact/issues/28)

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
| M6 Empirical multi-market study | Deferred | Authorized daily volume and publication permission were unavailable. |
| M7 Testing and release hardening | Complete | Container preview, browser coverage, and upload security. |

## Project material

- [Portfolio project](https://ahmershah.dev/projects/closureimpact)
- [Video walkthrough](https://ahmershah.dev/projects/closureimpact/walkthrough-720.mp4)
- [Case study on the report, estimators, and verification](https://ahmershah.dev/blogs/closureimpact-case-study-market-closure-volume)
- [Article on the donor-shock simulation](https://ahmershah.dev/blogs/a-trading-rebound-can-fail-its-own-checks)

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

Choose a simulated closure or the published PSX case. Upload an authorized `date,volume` CSV or gzip-compressed `.csv.gz`
to recompute the PSX result locally.


## Build the research report

```sh
uv run --locked --extra report python -m closureimpact.report
```

Open `build/site/report/index.html` from a local HTTP server. Add `--psx-csv /path/to/ready-market.csv`
to include figures from an authorized local file. The default report uses simulations.


## Stack

| Layer | Tools |
| --- | --- |
| Analysis | Python, pandas, NumPy, SciPy, statsmodels |
| Causal design and estimator interfaces | pgmpy, skpro, scikit-base |
| Visualization and documentation | Streamlit, MkDocs, Matplotlib |
| Local container preview | Docker Compose, Nginx, ClamAV |
| Quality checks | uv, pytest, Ruff, mypy, Playwright, pip-audit, GitHub Actions |


## Run the container preview

```sh
docker compose up --build -d --wait
```

Open the [portfolio](http://127.0.0.1:8080/), [research report](http://127.0.0.1:8080/report/),
or [interactive explorer](http://127.0.0.1:8080/explorer/). The Compose preview binds to
loopback. It includes the malware scanner and request limits. See the
[verification guide](docs/verification.md) for the browser and security checks.

## Screenshots

<table>
<tr>
  <td align="center" width="50%"><strong>Portfolio</strong><br><img src="docs/screenshots/portfolio.png" alt="Homepage with the PSX evidence card" width="450"></td>
  <td align="center" width="50%"><strong>Research report</strong><br><img src="docs/screenshots/report.png" alt="Research report with the PSX estimate, prediction interval, and study navigation" width="450"></td>
</tr>
<tr>
  <td align="center" width="50%"><strong>Desktop explorer</strong><br><img src="docs/screenshots/explorer.png" alt="Closure and estimator controls with diagnostic results" width="450"></td>
  <td align="center" width="50%"><strong>Mobile research report</strong><br><img src="docs/screenshots/mobile.png" alt="Research report and its PSX evidence card at phone width" width="245"></td>
</tr>
</table>

## Architecture

```mermaid
flowchart LR
  Browser --> Gateway["Nginx on loopback"]
  Gateway --> Site["Portfolio and MkDocs report"]
  Gateway <-->|"HTTP and WebSocket"| Explorer["Streamlit explorer"]
  Explorer -->|"Bounded CSV or gzip upload"| Validator["Content validation"]
  Validator --> Scanner["ClamAV in Docker"]
  Validator --> Analysis["Python estimators and diagnostics"]
  CSV["Authorized local datasets"] --> Analysis
  Registry["Reviewed closure notices"] --> Analysis
  Analysis --> Site
```

The data model describes relationships among files and in-memory records.

```mermaid
erDiagram
  EXCHANGE ||--o{ CALENDAR_DAY : defines
  EXCHANGE ||--o{ CLOSURE_EPISODE : experiences
  CLOSURE_EPISODE ||--|{ CLOSURE_DAY : groups
  CALENDAR_DAY ||--o| VOLUME_OBSERVATION : has
  CALENDAR_DAY ||--o| CLOSURE_DAY : classifies
  CLOSURE_EPISODE ||--o{ COMPARISON : anchors
  COMPARISON ||--o{ DIAGNOSTIC : records

  CALENDAR_DAY {
    string exchange
    date trading_date
    boolean is_open
  }
  VOLUME_OBSERVATION {
    string exchange
    date trading_date
    float volume_shares
  }
  CLOSURE_EPISODE {
    string exchange
    date first_closed
    date last_closed
    date announced_on
    string kind
  }
  COMPARISON {
    string episode
    string method
    int horizon
    float estimate
  }
```

## Causal assumptions

```mermaid
flowchart LR
  Weekday --> Closure
  Weekday --> Volume["Log trading volume"]
  Time["Calendar time"] --> Closure
  Time --> Volume
  Closure --> Anticipation
  Anticipation --> Volume
  Closure --> Volume
```

The adjustment set uses weekday and calendar time. See the
[analysis plan](docs/analysis-plan.md) for the estimand and assumptions.

## Out of scope

Price prediction, trading signals, investment advice.

## Citation

See [CITATION.cff](https://github.com/ahmershahdev/closureimpact/blob/main/CITATION.cff) for the recommended software citation.

## License

ClosureImpact is licensed under the [MIT License](LICENSE).
