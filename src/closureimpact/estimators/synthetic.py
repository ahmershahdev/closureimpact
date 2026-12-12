from __future__ import annotations

from datetime import date
from typing import Self

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from .comparison import comparison_sample, gap_estimates
from .event_study import FloatArray, WindowEstimator


def _simplex_weights(predictors: FloatArray, target: FloatArray) -> FloatArray:
    count = predictors.shape[1]
    initial = np.full(count, 1 / count)
    if count == 1:
        return initial

    def loss(weights: FloatArray) -> float:
        error = predictors @ weights - target
        return float(error @ error)

    def gradient(weights: FloatArray) -> FloatArray:
        return 2 * predictors.T @ (predictors @ weights - target)

    result = minimize(
        loss,
        initial,
        jac=gradient,
        bounds=[(0.0, 1.0)] * count,
        constraints=[{"type": "eq", "fun": lambda weights: weights.sum() - 1}],
        method="SLSQP",
        options={"ftol": 1e-12},
    )
    if not result.success:
        raise ValueError(f"Synthetic control weight fitting failed: {result.message}")
    return np.asarray(result.x, dtype=np.float64)


class SyntheticControl(WindowEstimator):
    def __init__(self, baseline_sessions: int = 20, window: int = 3) -> None:
        self.baseline_sessions = baseline_sessions
        self.window = window
        super().__init__()

    def fit(self, volume: pd.Series[float], closure_date: date, *, donors: pd.DataFrame) -> Self:
        sample = comparison_sample(
            volume, closure_date, donors, self.baseline_sessions, self.window
        )
        train = self.baseline_sessions * 2 // 3
        target = sample.target - sample.target[:train].mean()
        predictors = sample.donors - sample.donors[:train].mean(axis=0)
        weights = _simplex_weights(predictors[:train], target[:train])
        gap = target - predictors @ weights
        held_out = gap[train : self.baseline_sessions]
        self._estimates = gap_estimates(gap, sample, baseline_start=train)
        self._weights = dict(zip(sample.names, map(float, weights), strict=True))
        self._diagnostics = {
            "baseline_sessions": float(self.baseline_sessions),
            "window_sessions": float(self.window),
            "donor_count": float(len(sample.names)),
            "training_sessions": float(train),
            "calibration_rmse": float(np.sqrt(np.mean(held_out**2))),
        }
        self._is_fitted = True
        return self

    def weights(self) -> dict[str, float]:
        self.check_is_fitted()
        return self._weights.copy()
