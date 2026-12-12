# ClosureImpact

Measures what a market closure does to trading. When an exchange shuts for a day nobody planned for, does the volume
move to the days around it, go elsewhere, or disappear?

## The problem

Comparing volume before and after a closure mixes the closure with everything else that happened that week. Exchanges in
Pakistan and the Gulf are a useful test: the same holiday can close them on different days, and some closures are
announced only a day or two ahead.

## What makes it different

- Separates planned closures from surprise ones by using the announcement date, not only the closing date
- Neighbouring exchanges that stayed open serve as the comparison group
- Three methods answer the same question; the report shows where they disagree
- Every estimate comes with placebo tests and a sensitivity check, and a weak result is reported as weak
- Closures come from a sourced register, with a link to the notice for each

## Status

M1 through M3 are complete. The first PSX case study covers the November 2022 Iqbal Day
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

## License

MIT.
