# Robustness results

Generate the table with the locked environment. The default run uses two simulations
with a known post-closure effect. The second simulation adds a shock to one donor
after the closure so the exchange placebo and donor-removal checks can flag it.

```sh
uv sync --locked
uv run --locked python -m closureimpact.robustness
uv run --locked python -m closureimpact.robustness --psx-csv /path/to/psx-ready.csv
```

## Read the table

- The effect and 95% interval are percentage differences in geometric mean daily volume.
- Holm-adjusted p-values cover the full family printed by each run. The prespecified alpha
  is 0.05. For the simulations the family includes every method and case shown.
- A failed row names the checks it failed. An inconclusive row lists the checks that
  need more observations. The adjusted hypothesis test and the diagnostic status
  appear in separate columns.
- The date-placebo check compares prior same-weekday estimates with the single-market
  event study. It needs at least nine placebos and flags a rank probability above 0.10.
  An open-market placebo flags a comparison when any placebo is at least as large as
  its estimated effect in absolute terms.
- The donor-removal and held-out synthetic-fit thresholds are 0.10 on the log scale.
  The pre-trend and volume-calibration checks use 0.05 for their individual diagnostic
  p-values. The confounding scenario uses a 25 percentage point prevalence difference
  and a 25% volume shift.

The specification explains the interval assumptions, holdout and sensitivity calculation.
[Analysis plan](analysis-plan.md) ·
[statsmodels Holm reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html) ·
[skpro lognormal reference](https://skpro.readthedocs.io/en/latest/api_reference/auto_generated/skpro.distributions.LogNormal.html)

## Simulated results

Both scenarios use the same target series. The known post-closure effect is 22.1%.
The donor shock affects one comparison exchange.

| Scenario | Method | Effect (%) | 95% interval (%) | Holm p-value | Checks |
| --- | --- | ---: | ---: | ---: | --- |
| Rebound | Event study | 28.5 | 18.1 to 39.8 | 0.000067 | Passed |
| Rebound | Difference-in-differences | 21.7 | 18.1 to 25.4 | <0.000001 | Passed |
| Rebound | Synthetic control | 21.7 | 17.8 to 25.7 | 0.000032 | Passed |
| Donor shock | Event study | 28.5 | 18.1 to 39.8 | 0.000067 | Passed |
| Donor shock | Difference-in-differences | 2.2 | −0.9 to 5.3 | 0.151 | Failed |
| Donor shock | Synthetic control | 7.2 | 3.8 to 10.8 | 0.00395 | Failed |

In the donor-shock scenario, both comparison methods fail the placebo-exchange,
donor-removal and hidden-confounding checks. The synthetic control's adjusted
p-value stays below 0.05 while its diagnostic status shows the failure.

## Real PSX case

The first post-closure estimate was 39.4% above the baseline forecast, with a 95%
prediction interval from 13.9% below to 125.8% above it and an adjusted p-value of 0.161.
The interval includes zero
before allowing for hidden confounding. The study CSV covers 26 required sessions.
The real-data row marks date placebos, exchange placebos and volume calibration as
unavailable with these inputs. [PSX result and input sources](results/psx-iqbal-day-2022.md)

## Where activity went in the synthetic accounting case

Out of 100 units of expected closure-day traded value, 25 appeared as excess value before
the closure, 35 after it and 25 in the comparison market. The remaining 15 units were
unrecovered over the measured window and markets. The calculation uses signed differences
and a common currency. Market-level totals cannot link particular orders across markets
or say what happened after the observation window. [Calendar and currency inputs](data.md)
