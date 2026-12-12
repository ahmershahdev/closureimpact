import argparse
import json
from datetime import date
from math import expm1
from pathlib import Path

import pandas as pd

from closureimpact.closures import Exchange, load_register
from closureimpact.data.psx import PSXLoader
from closureimpact.estimators.event_study import EventStudy, Window

PSX_EVENT_DATE = date(2022, 11, 9)


def estimate_iqbal_day(path: Path) -> dict[str, object]:
    event = next(event for event in load_register(Exchange.PSX) if event.date == PSX_EVENT_DATE)
    volume = PSXLoader().load(path)
    closure = pd.Timestamp(event.date)
    if closure in volume.index and volume.loc[closure] != 0:
        raise ValueError("Positive PSX volume on the documented closure")
    dates = pd.bdate_range("2022-10-07", "2022-11-14", name="date").drop([closure])
    if not dates.isin(volume.index).all():
        missing = dates[~dates.isin(volume.index)].strftime("%Y-%m-%d").tolist()
        raise ValueError(f"Missing required PSX sessions: {', '.join(missing)}")
    fitted = EventStudy().fit(volume.reindex(dates), event.date)

    def output(window: Window) -> dict[str, float | list[float]]:
        return {
            "percent_difference": 100 * expm1(fitted.effect(window)),
            "interval_95_percent": [100 * expm1(limit) for limit in fitted.interval(window)],
        }

    return {
        "exchange": event.exchange,
        "closure_date": event.date.isoformat(),
        "before": output("before"),
        "after": output("after"),
        "diagnostics": fitted.diagnostics(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Estimate abnormal volume around PSX Iqbal Day")
    parser.add_argument("csv", type=Path, help="Local Ready Market CSV with date,volume columns")
    args = parser.parse_args()
    try:
        result = estimate_iqbal_day(args.csv)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
