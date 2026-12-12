from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Self

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .event_study import (
    FloatArray,
    Window,
    WindowEstimate,
    WindowEstimator,
    _log_volume,
    _session_index,
)


@dataclass(frozen=True, slots=True)
class ComparisonSample:
    target: FloatArray
    donors: FloatArray
    names: tuple[str, ...]
    baseline_dates: pd.DatetimeIndex
    baseline_sessions: int
    window: int


def comparison_sample(
    volume: pd.Series[float],
    closure_date: date,
    donors: pd.DataFrame,
    baseline_sessions: int,
    window: int,
) -> ComparisonSample:
    if baseline_sessions < 10 or window < 1:
        raise ValueError("Use at least ten baseline sessions and a positive event window")
    if donors.shape[1] == 0 or not donors.columns.is_unique:
        raise ValueError("Choose one or more distinct donor exchanges")
    if not all(isinstance(name, str) for name in donors.columns):
        raise ValueError("Donor columns must have exchange names")
    index = _session_index(volume)
    _session_index(donors.iloc[:, 0])
    date_index = pd.Timestamp(closure_date)
    pre = index[index < date_index][-(baseline_sessions + window) :]
    post = index[index > date_index][:window]
    if len(pre) != baseline_sessions + window or len(post) != window:
        raise ValueError("Insufficient matched sessions around the closure")
    selected = pre.append(post)
    target = _log_volume(volume.reindex(selected))
    aligned = donors.reindex(selected)
    matrix = np.column_stack([_log_volume(aligned[name]) for name in aligned.columns])
    return ComparisonSample(
        target,
        matrix,
        tuple(str(name) for name in aligned.columns),
        pre[:baseline_sessions],
        baseline_sessions,
        window,
    )


def gap_estimates(
    gap: FloatArray, sample: ComparisonSample, *, baseline_start: int = 0
) -> dict[Window, WindowEstimate]:
    size = sample.baseline_sessions
    baseline = gap[baseline_start:size]
    standard_error = float(baseline.std(ddof=1) * np.sqrt(1 / len(baseline) + 1 / sample.window))
    degrees = len(baseline) - 1
    return {
        "before": WindowEstimate(
            float(gap[size : size + sample.window].mean() - baseline.mean()),
            standard_error,
            degrees,
        ),
        "after": WindowEstimate(
            float(gap[-sample.window :].mean() - baseline.mean()), standard_error, degrees
        ),
    }


class DifferenceInDifferences(WindowEstimator):
    def __init__(self, baseline_sessions: int = 20, window: int = 3) -> None:
        self.baseline_sessions = baseline_sessions
        self.window = window
        super().__init__()

    def fit(self, volume: pd.Series[float], closure_date: date, *, donors: pd.DataFrame) -> Self:
        sample = comparison_sample(
            volume, closure_date, donors, self.baseline_sessions, self.window
        )
        gap = sample.target - sample.donors.mean(axis=1)
        time = (sample.baseline_dates - sample.baseline_dates[0]).days.to_numpy(dtype=float) / 7
        baseline = gap[: self.baseline_sessions]
        trend = sm.OLS(baseline, np.column_stack([np.ones(len(time)), time])).fit()
        p_value = 1.0 if baseline.std() < 1e-12 else float(trend.pvalues[1])
        self._estimates = gap_estimates(gap, sample)
        self._diagnostics = {
            "baseline_sessions": float(self.baseline_sessions),
            "window_sessions": float(self.window),
            "donor_count": float(len(sample.names)),
            "pretrend_log_gap_per_week": float(trend.params[1]),
            "pretrend_p_value": p_value,
            "pretrend_rejected_at_05": float(p_value < 0.05),
        }
        self._is_fitted = True
        return self
