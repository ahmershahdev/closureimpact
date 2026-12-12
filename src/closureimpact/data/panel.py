from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from closureimpact.closures import Closure, Exchange, load_register

_DFM_WEEKEND_CHANGE = pd.Timestamp("2022-01-01")


@dataclass(frozen=True, slots=True)
class MarketPanel:
    volume: pd.DataFrame
    scheduled: pd.DataFrame

    @property
    def missing(self) -> pd.DataFrame:
        return self.scheduled & self.volume.isna()


@dataclass(frozen=True, slots=True)
class ComparisonInputs:
    target: pd.Series[float]
    donors: pd.DataFrame


def _scheduled_sessions(exchange: Exchange, dates: pd.DatetimeIndex) -> NDArray[np.bool_]:
    weekdays = dates.day_of_week
    friday_saturday = (weekdays != 4) & (weekdays != 5)
    saturday_sunday = weekdays < 5
    if exchange in (Exchange.TADAWUL, Exchange.QSE):
        return np.asarray(friday_saturday, dtype=np.bool_)
    if exchange == Exchange.DFM:
        return np.where(dates < _DFM_WEEKEND_CHANGE, friday_saturday, saturday_sunday)
    return np.asarray(saturday_sunday, dtype=np.bool_)


def market_panel(
    series: Mapping[Exchange, pd.Series[float]],
    start: date,
    end: date,
    *,
    calendar_closures: Collection[Closure] = (),
) -> MarketPanel:
    if not series or end < start:
        raise ValueError("Supply one or more markets and a valid date range")
    dates = pd.date_range(start, end, name="date")
    schedule = pd.DataFrame(index=dates)
    volume = pd.DataFrame(index=dates)
    for exchange, observations in series.items():
        index = observations.index
        if (
            not isinstance(index, pd.DatetimeIndex)
            or index.hasnans
            or index.tz is not None
            or not index.is_unique
            or not index.equals(index.normalize())
        ):
            raise ValueError(f"{exchange} needs unique local calendar dates")
        closed = [
            pd.Timestamp(record.date)
            for record in (*load_register(exchange), *calendar_closures)
            if record.exchange == exchange
        ]
        key = exchange.value
        schedule[key] = _scheduled_sessions(exchange, dates) & ~dates.isin(closed)
        aligned = observations.reindex(dates)
        observed = aligned.dropna().to_numpy(dtype=float)
        if not np.isfinite(observed).all() or np.any(observed < 0):
            raise ValueError(f"{exchange} needs finite, nonnegative volume")
        if (aligned.fillna(0).gt(0) & ~schedule[key]).any():
            raise ValueError(f"{exchange} has positive volume on a closed date")
        volume[key] = aligned.where(schedule[key])
    return MarketPanel(volume, schedule)


def comparison_inputs(
    panel: MarketPanel, target: Exchange, closure_date: date, donors: Collection[Exchange]
) -> ComparisonInputs:
    day = pd.Timestamp(closure_date)
    donor_names = [donor.value for donor in dict.fromkeys(donors) if donor != target]
    target_name = target.value
    if day not in panel.volume.index or not {target_name, *donor_names} <= set(
        panel.volume.columns
    ):
        raise ValueError("Target, donors and closure date must be in the panel")
    normal_session = _scheduled_sessions(target, pd.DatetimeIndex([day]))[0]
    if bool(panel.scheduled.at[day, target_name]) or not normal_session:
        raise ValueError("The target must have a documented closure date")
    eligible = [name for name in donor_names if bool(panel.scheduled.at[day, name])]
    if not eligible:
        raise ValueError("No donor was open on the closure date")
    if panel.volume.loc[day].reindex(eligible).isna().any():
        raise ValueError("An eligible donor has missing volume on the closure date")
    shared = panel.scheduled[[target_name, *eligible]].all(axis=1)
    return ComparisonInputs(
        panel.volume.loc[shared, target_name], panel.volume.loc[shared, eligible]
    )


def convert_traded_value(local_values: pd.DataFrame, base_per_local: pd.DataFrame) -> pd.DataFrame:
    rates = base_per_local.reindex_like(local_values)
    rate_ok = np.isfinite(rates) & rates.gt(0)
    if (local_values.notna() & ~rate_ok).any(axis=None):
        raise ValueError("Every reported value needs a positive same-date FX rate")
    values = local_values.to_numpy(dtype=float)
    if np.isinf(values).any() or np.any(values < 0):
        raise ValueError("Local traded value must be finite and nonnegative")
    return local_values * rates
