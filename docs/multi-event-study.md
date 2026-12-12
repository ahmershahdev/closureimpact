# Compare closure episodes

Run the local study on an [authorized market panel](market-panel.md). The command writes
aggregate results to the supplied output directory.

```sh
uv run --locked python -m closureimpact.study /private/study.toml --output /private/closure-study
```

| File | What it contains |
| --- | --- |
| `episodes.csv` | Every reviewed candidate, source, notice date and duration, with eligible donor names. |
| `comparisons.csv` | Difference-in-differences and synthetic-control estimates, intervals, Holm-adjusted probabilities and diagnostic flags. |
| `spillovers.csv` | Abnormal volume during the actual closure dates on exchanges that stayed open, with a separate multiplicity adjustment. |
| `notice-groups.csv` | Counts and descriptive geometric mean effects by closure kind, notice band, method and horizon. |
| `unavailable.csv` | Candidates and methods that could not be estimated, with reasons. |
| `provenance.json` | Input fingerprints, coverage, segment, and public source links. |

The same baseline and donor group are used for the 3- and 10-session comparisons.
Days refer to shared open sessions. During-closure donor diagnostics use the actual
closure dates in the exchange calendars. See the [analysis plan](analysis-plan.md).

Short-notice closures can differ from planned closures in their reasons and timing.
Group means summarize the observed episodes. A donor anomaly can reflect common news
or trading elsewhere. The study records the anomaly because either explanation can
weaken the comparison. Use applicable permission before sharing real results.
