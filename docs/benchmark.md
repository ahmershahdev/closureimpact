# Synthetic benchmark

Run the benchmark with a fixed seed and compare an estimator's predictions with known
closure effects. The exchange names label synthetic series with different trading weeks.
The benchmark uses generated observations throughout.

## Generate the files

```sh
uv run --locked python -m closureimpact.benchmark generate --seed 817 --replications 12 --output build/benchmark
```

| File | What it contains |
| --- | --- |
| `observations.csv` | Cash-equities-style synthetic share counts for four exchange calendars. Missing volume on a closed session stays blank. |
| `truth.csv` | The target, closure date, notice length, true post-closure log effect and injected donor change for each scenario, seed and horizon. |
| `predictions.csv` | Built-in comparison estimates, intervals and diagnostic flags in the scoring format. |
| `scores.csv` | Expected and fitted counts, log-scale bias, root mean squared error, and empirical 95% interval coverage. |
| `manifest.json` | Benchmark version, starting seed, replication count and origins. |
| `cases/` | Case sheets for the first seed showing the simulated conditions and fitted results. |

Each seed has a null, a planned rebound, a surprise decline and a donor-shock scenario.
The last scenario shifts an eligible donor during the target closure and follow-up period.
This lets you examine bias and whether the donor anomaly diagnostic flags a comparison.
The report bundles a two-seed preview for quick inspection. Use a larger replication count
to assess coverage and score variation.

## Score another estimator

Write predictions with columns `scenario,seed,horizon,method,estimate_log,lower_95_log,upper_95_log`.
Use log-ratio units. Associate each prediction with one scenario, seed and horizon and
use a method name consistently. The output reports fitted counts alongside expected ones,
so missing results stay visible.

```sh
uv run --locked python -m closureimpact.benchmark score build/benchmark/truth.csv my-predictions.csv --output build/benchmark/my-scores.csv
```

The observations and case sheets are reproducible with the repository's locked dependencies.
Bias and coverage describe the simulation. Market data, calendar accuracy and identification
still need separate review for an empirical comparison. [Multi-event workflow](multi-event-study.md)
