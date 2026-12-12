from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from typing import Self

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import binomtest
from skbase.base import BaseEstimator
from skpro.distributions import LogNormal

from closureimpact.estimators.event_study import _log_volume, _session_index, _weekday_design


@dataclass(frozen=True, slots=True)
class Calibration:
    nominal: float
    empirical: float
    sessions: int
    p_value: float


class ProbabilisticVolume(BaseEstimator):  # type: ignore[misc]
    def fit(self, training: pd.Series[float]) -> Self:
        dates = _session_index(training)
        if len(dates) < 10:
            raise ValueError("Volume distribution needs ten or more training sessions")
        weekdays = sorted(set(dates.day_of_week))
        predictors = _weekday_design(dates, dates[0], weekdays)
        if np.linalg.matrix_rank(predictors) != predictors.shape[1]:
            raise ValueError("Training trend and weekdays do not identify the model")
        fitted = sm.OLS(_log_volume(training), predictors).fit()
        self._origin = dates[0]
        self._training_end = dates[-1]
        self._weekdays = weekdays
        self._parameters = np.asarray(fitted.params, dtype=np.float64)
        self._covariance = np.asarray(fitted.cov_params(), dtype=np.float64)
        self._residual_variance = float(fitted.scale)
        self._is_fitted = True
        return self

    def predict_proba(self, dates: pd.DatetimeIndex) -> LogNormal:
        self.check_is_fitted()
        if (
            dates.empty
            or dates.hasnans
            or dates.tz is not None
            or not dates.equals(dates.normalize())
        ):
            raise ValueError("Supply nonempty local dates at midnight for prediction")
        predictors = _weekday_design(dates, self._origin, self._weekdays)
        means = predictors @ self._parameters
        variance = self._residual_variance + np.einsum(
            "ij,jk,ik->i", predictors, self._covariance, predictors
        )
        return LogNormal(
            mu=means.reshape(-1, 1),
            sigma=np.sqrt(np.maximum(variance, 1e-12)).reshape(-1, 1),
            index=dates,
            columns=pd.Index(["volume"]),
        )

    def calibrate(
        self, held_out: pd.Series[float], levels: Collection[float] = (0.5, 0.8, 0.95)
    ) -> tuple[Calibration, ...]:
        self.check_is_fitted()
        dates = _session_index(held_out)
        if len(dates) < 5 or dates[0] <= self._training_end:
            raise ValueError("Calibration needs at least five sessions after training")
        if not levels or any(
            not np.isfinite(level) or level <= 0 or level >= 1 for level in levels
        ):
            raise ValueError("Use nominal coverage levels between zero and one")
        outcomes = np.exp(_log_volume(held_out))
        distribution = self.predict_proba(dates)
        scores = []
        for level in levels:
            tail = (1 - level) / 2
            quantiles: pd.DataFrame = distribution.quantile([tail, 1 - tail])
            lower, upper = quantiles.to_numpy(dtype=float).T
            hits = int(np.count_nonzero((outcomes >= lower) & (outcomes <= upper)))
            scores.append(
                Calibration(
                    level,
                    hits / len(dates),
                    len(dates),
                    float(binomtest(hits, len(dates), level).pvalue),
                )
            )
        return tuple(scores)
