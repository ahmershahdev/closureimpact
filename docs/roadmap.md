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
- [ ] Difference-in-differences with pre-trend checks
- [ ] Synthetic control built from open exchanges
- [ ] Handle different weekends (Friday and Saturday, Saturday and Sunday), currencies and missing days
- [ ] Planned against surprise closures, split by days of notice

## M3 Robustness and uncertainty

Target: 2027-05-31. Find out how far each result can be trusted.

- [ ] Placebo dates and placebo exchanges
- [ ] Sensitivity to an unmeasured confounder
- [ ] Correction for testing many closures at once
- [ ] Probabilistic volume model with skpro and a calibration check
- [ ] Where does the volume go: before, after, another market, or lost?
- [ ] A results table that marks estimates failing a check

## M4 Report, app and v1.0.0

Target: 2027-06-30. Something a reader can question.

- [ ] Reproducible report: one command from data to figures
- [ ] Streamlit app: choose a closure, see the estimate, the comparison group and the checks
- [ ] Limitations section written for a reader without statistics training
- [ ] Documentation, screenshots, walkthrough video, portfolio page
- [ ] Tagged release v1.0.0 with a citation file
