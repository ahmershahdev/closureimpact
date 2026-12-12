from datetime import date

import numpy as np
import pandas as pd
import pytest

from closureimpact.closures import Exchange
from closureimpact.data.panel import comparison_inputs, convert_traded_value, market_panel


def test_weekends_closure_dates_and_missing_sessions_stay_distinct() -> None:
    start, end = date(2022, 11, 4), date(2022, 11, 11)
    closure = date(2022, 11, 9)
    friday, sunday, monday, wednesday = pd.to_datetime(
        ["2022-11-04", "2022-11-06", "2022-11-07", "2022-11-09"]
    )
    psx = pd.Series([100.0], index=pd.DatetimeIndex([friday]))
    tadawul = pd.Series([110.0, 125.0], index=pd.DatetimeIndex([sunday, wednesday]))
    dfm = pd.Series([130.0, 140.0], index=pd.DatetimeIndex([friday, wednesday]))
    panel = market_panel(
        {Exchange.PSX: psx, Exchange.TADAWUL: tadawul, Exchange.DFM: dfm}, start, end
    )

    assert not panel.scheduled.at[friday, "TADAWUL"]
    assert not panel.scheduled.at[sunday, "DFM"]
    assert panel.scheduled.at[sunday, "TADAWUL"]
    assert panel.missing.at[monday, "PSX"]
    assert not panel.missing.at[wednesday, "PSX"]

    inputs = comparison_inputs(panel, Exchange.PSX, closure, [Exchange.DFM, Exchange.TADAWUL])
    assert friday not in inputs.donors.index
    assert sunday not in inputs.donors.index
    assert monday in inputs.donors.index
    assert pd.isna(inputs.target.loc[monday])
    assert list(inputs.donors) == ["DFM", "TADAWUL"]
    with pytest.raises(ValueError, match="documented"):
        comparison_inputs(panel, Exchange.PSX, start, [Exchange.DFM])
    with pytest.raises(ValueError, match="documented"):
        comparison_inputs(panel, Exchange.PSX, sunday.date(), [Exchange.TADAWUL])
    with pytest.raises(ValueError, match="No donor"):
        comparison_inputs(panel, Exchange.PSX, closure, [])
    with pytest.raises(ValueError, match="missing volume"):
        comparison_inputs(
            market_panel({Exchange.PSX: psx, Exchange.DFM: dfm.iloc[:1]}, start, end),
            Exchange.PSX,
            closure,
            [Exchange.DFM],
        )
    with pytest.raises(ValueError, match="closed date"):
        market_panel({Exchange.PSX: tadawul}, start, end)


def test_dubai_weekend_before_schedule_change() -> None:
    friday, sunday = pd.to_datetime(["2021-12-24", "2021-12-26"])
    series = pd.Series([120.0], index=pd.DatetimeIndex([sunday]))
    panel = market_panel({Exchange.DFM: series}, friday.date(), sunday.date())
    assert not panel.scheduled.at[friday, "DFM"]
    assert panel.scheduled.at[sunday, "DFM"]


def test_fx_conversion_uses_same_market_and_day() -> None:
    values = pd.DataFrame({"AED": [100.0, np.nan], "SAR": [200.0, 240.0]})
    rates = pd.DataFrame({"SAR": [0.25, 0.2], "AED": [0.3, np.nan]})
    converted = convert_traded_value(values, rates)
    assert converted["SAR"].tolist() == [50.0, 48.0]
    assert converted["AED"].iloc[0] == 30.0
    assert np.isnan(converted["AED"].iloc[1])
    with pytest.raises(ValueError, match="FX rate"):
        convert_traded_value(values, rates.iloc[:1])
    with pytest.raises(ValueError, match="nonnegative"):
        convert_traded_value(-values, rates)
