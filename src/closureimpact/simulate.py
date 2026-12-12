from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd


@dataclass(frozen=True, slots=True)
class SimulatedClosure:
    volume: pd.Series[float]
    counterfactual: pd.Series[float]
    closure_date: date
    holidays: tuple[date, ...]
    pre_log_effect: float
    post_log_effect: float


def simulate_closure(
    *,
    seed: int = 817,
    pre_log_effect: float = 0.08,
    post_log_effect: float = 0.20,
    window: int = 3,
    noise: float = 0.05,
) -> SimulatedClosure:
    if not 1 <= window <= 24 or not np.isfinite(noise) or noise < 0:
        raise ValueError("Use a window of 1–24 sessions and finite, nonnegative noise")
    if not np.isfinite([pre_log_effect, post_log_effect]).all():
        raise ValueError("Effects must be finite")
    weekdays = pd.bdate_range("2020-01-06", periods=120, name="date")
    holidays = weekdays[[11, 44, 72, 101]]
    sessions = weekdays.difference(holidays)
    closed = sessions[85]
    weekday_effect = np.array([-0.12, 0.03, 0.0, 0.07, -0.09])
    elapsed = (sessions - sessions[0]).days.to_numpy(dtype=float)
    baseline = 17.5 + 0.002 * elapsed + weekday_effect[sessions.day_of_week]
    observed = baseline + np.random.default_rng(seed).normal(0, noise, len(sessions))
    affected = observed.copy()
    affected[85 - window : 85] += pre_log_effect
    affected[86 : 86 + window] += post_log_effect
    volume = pd.Series(np.exp(affected), index=sessions, name="volume").drop(closed)
    counterfactual = pd.Series(np.exp(observed), index=sessions, name="volume")
    return SimulatedClosure(
        volume,
        counterfactual,
        closed.date(),
        tuple(day.date() for day in holidays),
        pre_log_effect,
        post_log_effect,
    )
