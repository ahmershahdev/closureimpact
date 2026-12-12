from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from math import fsum

import numpy as np
import pandas as pd


@dataclass(frozen=True, slots=True)
class VolumeAccounting:
    currency: str
    expected_closed_day: float
    before: float
    after: float
    other_markets: dict[str, float]
    unrecovered: float


def account_for_volume(
    observed: pd.DataFrame,
    expected: pd.DataFrame,
    *,
    target: str,
    closure_date: date,
    before: Sequence[date],
    after: Sequence[date],
    currency: str,
) -> VolumeAccounting:
    if re.fullmatch(r"[A-Z]{3}", currency) is None:
        raise ValueError("Use the shared three-letter currency code")
    if not before or not after or max(before) >= closure_date or min(after) <= closure_date:
        raise ValueError("Supply nonempty before and after dates on the correct sides")
    window = pd.DatetimeIndex([*before, closure_date, *after])
    if not window.is_unique:
        raise ValueError("Event window dates must be unique")
    if (
        not observed.index.is_unique
        or not expected.index.is_unique
        or not observed.columns.is_unique
        or not expected.columns.is_unique
        or not all(isinstance(column, str) for column in observed.columns)
        or target not in observed.columns
        or set(observed.columns) != set(expected.columns)
    ):
        raise ValueError("Observed and expected inputs need unique dates and matching markets")
    actual = observed.reindex(index=window).astype(float)
    forecast = expected.reindex(index=window, columns=observed.columns).astype(float)
    for table in (actual, forecast):
        values = table.to_numpy(dtype=float)
        if not np.isfinite(values).all() or np.any(values < 0):
            raise ValueError("Each market needs a finite nonnegative value for every window date")
    closure_position = len(before)
    observed_closed = float(actual[target].to_numpy(dtype=float)[closure_position])
    expected_closed = float(forecast[target].to_numpy(dtype=float)[closure_position])
    if observed_closed != 0 or expected_closed <= 0:
        raise ValueError("A known closure needs zero observed and positive expected traded value")
    gap = actual - forecast
    before_gap = float(gap[target].iloc[: len(before)].sum())
    after_gap = float(gap[target].iloc[len(before) + 1 :].sum())
    other = {str(name): float(value) for name, value in gap.drop(columns=[target]).sum().items()}
    return VolumeAccounting(
        currency,
        expected_closed,
        before_gap,
        after_gap,
        other,
        expected_closed - before_gap - after_gap - fsum(other.values()),
    )
