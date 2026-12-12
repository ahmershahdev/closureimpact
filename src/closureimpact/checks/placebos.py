from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from datetime import date
from math import isfinite

import numpy as np
import pandas as pd

from closureimpact.estimators.comparison import DifferenceInDifferences
from closureimpact.estimators.event_study import EventStudy, _session_index
from closureimpact.estimators.synthetic import SyntheticControl


@dataclass(frozen=True, slots=True)
class PlaceboResult:
    effects: dict[str, float]
    rank_p_value: float | None


def _rank(placebos: dict[str, float], observed: float) -> PlaceboResult:
    if not isfinite(observed):
        raise ValueError("Observed effect must be finite")
    if not placebos:
        return PlaceboResult({}, None)
    exceedances = sum(abs(effect) >= abs(observed) - 1e-12 for effect in placebos.values())
    return PlaceboResult(placebos, (1 + exceedances) / (1 + len(placebos)))


def placebo_dates(
    volume: pd.Series[float],
    closure_date: date,
    *,
    exclusions: Collection[date] = (),
    baseline_sessions: int = 20,
    window: int = 3,
) -> PlaceboResult:
    estimator = EventStudy(baseline_sessions=baseline_sessions, window=window)
    observed = estimator.fit(volume, closure_date).effect()
    index = _session_index(volume)
    event = pd.Timestamp(closure_date)
    stop = int(index.searchsorted(event)) - window
    blocked = pd.to_datetime(sorted(exclusions))
    effects: dict[str, float] = {}
    for position in range(baseline_sessions + window, stop - window):
        candidate = index[position]
        if candidate.day_of_week != event.day_of_week:
            continue
        first = index[position - baseline_sessions - window]
        last = index[position + window]
        if np.any((blocked >= first) & (blocked <= last)):
            continue
        effects[candidate.date().isoformat()] = estimator.fit(volume, candidate.date()).effect()
    return _rank(effects, observed)


def placebo_exchanges(
    open_volumes: Mapping[str, pd.Series[float]],
    closure_date: date,
    observed: float,
    *,
    baseline_sessions: int = 20,
    window: int = 3,
) -> PlaceboResult:
    day = pd.Timestamp(closure_date)
    estimator = EventStudy(baseline_sessions=baseline_sessions, window=window)
    effects = {}
    for name, volume in open_volumes.items():
        if day not in volume.index or not np.isfinite(volume.loc[day]) or volume.loc[day] <= 0:
            raise ValueError(f"{name} needs a positive observation on the placebo date")
        effects[name] = estimator.fit(volume, closure_date).effect()
    return _rank(effects, observed)


def leave_one_donor_out(
    factory: Callable[[], DifferenceInDifferences | SyntheticControl],
    volume: pd.Series[float],
    closure_date: date,
    donors: pd.DataFrame,
) -> dict[str, float]:
    if donors.shape[1] < 2:
        return {}
    return {
        str(name): factory().fit(volume, closure_date, donors=donors.drop(columns=[name])).effect()
        for name in donors.columns
    }
