# ClosureImpact roadmap

GitHub milestones use the same names and dates. A milestone is done when every item is ticked, CI is green on `main`
and the README describes what now works.

## M1 MVP: one exchange, one estimate

Target: 2027-03-31. One defensible estimate with an interval, checked on simulated data first.

- [x] Package skeleton, CI, Ruff, mypy, coverage
- [x] Check which exchanges allow use of daily volume data; record the terms in `docs/data.md`
- [x] Closure register for one exchange with a source link per entry
- [x] Simulator with a known closure effect, holidays, trend and weekday pattern
- [x] Event-study estimator that recovers the simulated effect
- [x] Causal graph and analysis plan written before touching real data
- [x] First real estimate with an interval and a plain-language summary

## M2 Comparison groups across exchanges

Target: 2027-04-30. Use markets that stayed open as the comparison.

- [x] Loaders and closure registers for at least two more exchanges
- [x] Difference-in-differences with pre-trend checks
- [x] Synthetic control built from open exchanges
- [x] Handle different weekends (Friday and Saturday, Saturday and Sunday), currencies and missing days
- [x] Planned against surprise closures, split by days of notice

## M3 Robustness and uncertainty

Target: 2027-05-31. Find out how far each result can be trusted.

- [x] Placebo dates and placebo exchanges
- [x] Sensitivity to an unmeasured confounder
- [x] Correction for testing many closures at once
- [x] Probabilistic volume model with skpro and a calibration check
- [x] Where does the volume go: before, after, another market, or lost?
- [x] A results table that marks estimates failing a check

## M4 Report, app and v1.0.0

Target: 2027-06-30. Something a reader can question.

- [x] Reproducible report: one command from data to figures
- [x] Streamlit app: choose a closure, see the estimate, the comparison group and the checks
- [x] Limitations section written for a reader without statistics training
- [x] Documentation, screenshots, walkthrough video, portfolio page
- [x] Tagged release v1.0.0 with a citation file

## M5 Multi-market evidence and replication

The four-market workflow, diagnostics, and reproducible benchmark are ready for testing.

- [x] Validate authorized local panels and source closure notices for four exchanges
- [x] Compare planned and surprise episodes with longer windows and spillover checks
- [x] Build reproducible case studies and a known-effect synthetic benchmark

## M6 Empirical multi-market study

Deferred at project close. The multi-year empirical comparison was not run because authorized daily
cash-equities volume and permission to publish aggregate results were unavailable for the four exchanges.
The released project includes the PSX case study, the synthetic benchmark, and the workflow for authorized local data.
[Study decision](https://github.com/ahmershahdev/closureimpact/issues/28)

## M7 Testing and release hardening

- [x] Publish maintainer details and verify website sharing metadata
- [x] Harden uploads and local container serving
- [x] Exercise the site in isolated browser sessions and publish testing and architecture documentation
- [x] Publish the repository wiki with screenshots

## M8 Research report and portfolio release

- [x] Improve the report’s reading layout, navigation, and presentation of uncertainty
- [x] Publish the portfolio case study, article, walkthrough, and v1.1.0 release
