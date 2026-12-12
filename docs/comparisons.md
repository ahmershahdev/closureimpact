# Compare open exchanges

The comparison estimators accept authorized local share-count exports for PSX, Saudi Exchange
and Dubai Financial Market. Their source terms, date format and calendar requirements are
documented with the loaders. [Market data guide](data.md)

Use this workflow after reconciling all exchange calendars for the desired analysis dates.
Place the additional reviewed closure records for that range in a local `study-closures.csv`.

```python
from datetime import date
from pathlib import Path

from closureimpact.closures import Exchange, read_closures
from closureimpact.data import loader_for
from closureimpact.data.panel import comparison_inputs, market_panel
from closureimpact.estimators.comparison import DifferenceInDifferences
from closureimpact.estimators.synthetic import SyntheticControl

target = Exchange.PSX
donors = [Exchange.TADAWUL, Exchange.DFM]
closure = date(2022, 11, 9)
local = Path("/path/to/authorized/exports")
series = {
    market: loader_for(market).load(local / f"{market.value.lower()}.csv")
    for market in [target, *donors]
}
with (local / "study-closures.csv").open(encoding="utf-8") as source:
    calendar_closures = read_closures(source)
panel = market_panel(
    series,
    date(2022, 9, 1),
    date(2022, 11, 30),
    calendar_closures=calendar_closures,
)
inputs = comparison_inputs(panel, target, closure, donors)
for estimator in (DifferenceInDifferences(), SyntheticControl()):
    estimator.fit(inputs.target, closure, donors=inputs.donors)
    print(estimator.effect(), estimator.interval(), estimator.diagnostics())
```

Effects and interval endpoints are on the log scale. Use `100 * math.expm1(value)` for
percentage differences. The synthetic control also exposes fitted weights. Shared dates mean
the cross-market sample can differ from the single-exchange event study.
Both estimators have been checked on data with known simulated effects. The PSX case study
uses the single-market source coverage and the calendar in its analysis plan.

## Group by announcement notice

`summarize_notice_groups` takes one log effect per closure from the same method and
window. It groups the reviewed planned or surprise label alongside calendar days of
notice. The bands are same day, one or two days, and at least three days. Group means
are descriptive and give each closure equal weight. A formally scheduled holiday
can still have short notice.
