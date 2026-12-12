from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Literal, Self

import numpy as np
import pandas as pd
import statsmodels.api as sm
from numpy.typing import NDArray
from scipy.stats import t
from skbase.base import BaseEstimator

Window = Literal["before", "after"]
FloatArray = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class WindowEstimate:
    log_effect: float
    standard_error: float
    degrees_of_freedom: float

    def p_value(self) -> float:
        if self.standard_error == 0:
            return float(abs(self.log_effect) <= 1e-12)
        statistic = abs(self.log_effect) / self.standard_error
        return float(2 * t.sf(statistic, self.degrees_of_freedom))

    def interval(self, level: float = 0.95) -> tuple[float, float]:
        if not np.isfinite(level) or level <= 0.0 or level >= 1.0:
            raise ValueError("Interval level must be between zero and one")
        margin = float(t.ppf((1 + level) / 2, self.degrees_of_freedom)) * self.standard_error
        return self.log_effect - margin, self.log_effect + margin


def _session_index(volume: pd.Series[float]) -> pd.DatetimeIndex:
    index = volume.index
    if not isinstance(index, pd.DatetimeIndex):
        raise ValueError("Volume must be indexed by trading date")
    if index.hasnans or index.tz is not None or not index.equals(index.normalize()):
        raise ValueError("Use timezone-free trading dates at midnight")
    if not index.is_unique or not index.is_monotonic_increasing:
        raise ValueError("Trading dates must be sorted and unique")
    return index


def _log_volume(volume: pd.Series[float]) -> FloatArray:
    values = volume.to_numpy(dtype=np.float64, na_value=np.nan)
    if not np.isfinite(values).all() or np.any(values <= 0):
        raise ValueError("Selected sessions need positive, finite volume")
    return np.asarray(np.log(values), dtype=np.float64)


def _weekday_design(
    dates: pd.DatetimeIndex,
    origin: pd.Timestamp,
    weekday_levels: list[int],
) -> FloatArray:
    if not set(dates.day_of_week).issubset(weekday_levels):
        raise ValueError("Baseline does not cover event weekdays")
    return np.column_stack(
        [
            np.ones(len(dates)),
            (dates - origin).days.to_numpy(dtype=float) / 7,
            *(dates.day_of_week == weekday for weekday in weekday_levels[1:]),
        ]
    ).astype(np.float64)


class WindowEstimator(BaseEstimator):  # type: ignore[misc]
    _estimates: dict[Window, WindowEstimate]
    _diagnostics: dict[str, float]

    def effect(self, window: Window = "after") -> float:
        self.check_is_fitted()
        return self._estimates[window].log_effect

    def interval(self, window: Window = "after", level: float = 0.95) -> tuple[float, float]:
        self.check_is_fitted()
        return self._estimates[window].interval(level)

    def p_value(self, window: Window = "after") -> float:
        self.check_is_fitted()
        return self._estimates[window].p_value()

    def diagnostics(self) -> dict[str, float]:
        self.check_is_fitted()
        return self._diagnostics.copy()


class EventStudy(WindowEstimator):
    def __init__(self, baseline_sessions: int = 20, window: int = 3) -> None:
        self.baseline_sessions = baseline_sessions
        self.window = window
        super().__init__()

    def fit(self, volume: pd.Series[float], closure_date: date) -> Self:
        if self.baseline_sessions < 10 or self.window < 1:
            raise ValueError("Use at least ten baseline sessions and a positive event window")
        index = _session_index(volume)
        event = pd.Timestamp(closure_date)
        before = volume.loc[index < event]
        after = volume.loc[index > event].head(self.window)
        baseline = before.iloc[-(self.baseline_sessions + self.window) : -self.window]
        before = before.tail(self.window)
        if len(baseline) != self.baseline_sessions or len(after) != self.window:
            raise ValueError("Insufficient sessions around the closure")

        windows: dict[Window, pd.Series[float]] = {"before": before, "after": after}
        self._estimates, diagnostics = _forecast_windows(baseline, windows)
        self._diagnostics = {
            "baseline_sessions": len(baseline),
            "window_sessions": self.window,
            **diagnostics,
        }
        self._is_fitted = True
        return self


def _forecast_windows[Key: str](
    baseline: pd.Series[float], windows: dict[Key, pd.Series[float]]
) -> tuple[dict[Key, WindowEstimate], dict[str, float]]:
    baseline_dates = _session_index(baseline)
    weekday_levels = sorted(set(baseline_dates.day_of_week))
    origin = baseline_dates[0]
    predictors = _weekday_design(baseline_dates, origin, weekday_levels)
    if np.linalg.matrix_rank(predictors) != predictors.shape[1]:
        raise ValueError("Baseline trend and weekday model is not identified")
    result = sm.OLS(_log_volume(baseline), predictors).fit()

    def estimate(observed: pd.Series[float]) -> WindowEstimate:
        average_design = _weekday_design(_session_index(observed), origin, weekday_levels).mean(
            axis=0
        )
        effect = float(_log_volume(observed).mean() - average_design @ result.params)
        variance = float(
            average_design @ result.cov_params() @ average_design + result.scale / len(observed)
        )
        return WindowEstimate(effect, float(np.sqrt(variance)), float(result.df_resid))

    diagnostics = {
        "residual_log_sd": float(np.sqrt(result.scale)),
        "lag_one_residual_correlation": _lag_one(np.asarray(result.resid, dtype=np.float64)),
    }
    return {key: estimate(window) for key, window in windows.items()}, diagnostics


def forecast_contrast(baseline: pd.Series[float], observed: pd.Series[float]) -> WindowEstimate:
    if len(baseline) < 10 or observed.empty or baseline.index[-1] >= observed.index[0]:
        raise ValueError("Use at least ten baseline sessions before the assessment dates")
    estimates, _ = _forecast_windows(baseline, {"observed": observed})
    return estimates["observed"]


def _lag_one(residuals: FloatArray) -> float:
    left, right = residuals[:-1], residuals[1:]
    if min(left.std(), right.std()) < 1e-12:
        return 0.0
    return float(np.corrcoef(left, right)[0, 1])
