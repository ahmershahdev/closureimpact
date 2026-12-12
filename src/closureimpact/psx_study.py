from __future__ import annotations

from datetime import date
from math import expm1
from pathlib import Path
from typing import BinaryIO

import pandas as pd

from closureimpact.closures import Exchange, load_register
from closureimpact.data.psx import PSXLoader
from closureimpact.estimators.event_study import EventStudy, Window

PSX_EVENT_DATE = date(2022, 11, 9)


def load_iqbal_volume(path: Path | BinaryIO) -> pd.Series[float]:
    volume = PSXLoader().load(path)
    closure = pd.Timestamp(PSX_EVENT_DATE)
    if closure in volume.index and volume.loc[closure] != 0:
        raise ValueError("Positive PSX volume on the documented closure")
    dates = pd.bdate_range("2022-10-07", "2022-11-14", name="date").drop([closure])
    if not dates.isin(volume.index).all():
        missing = dates[~dates.isin(volume.index)].strftime("%Y-%m-%d").tolist()
        raise ValueError(f"Missing required PSX sessions: {', '.join(missing)}")
    return volume.reindex(dates)


def estimate_iqbal_day(path: Path) -> dict[str, object]:
    event = next(event for event in load_register(Exchange.PSX) if event.date == PSX_EVENT_DATE)
    fitted = EventStudy().fit(load_iqbal_volume(path), event.date)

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
