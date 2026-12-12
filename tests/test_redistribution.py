from datetime import date
from typing import TypedDict

import numpy as np
import pandas as pd
import pytest

from closureimpact.checks.redistribution import account_for_volume


def test_accounting_tracks_all_gaps_and_signed_remainder() -> None:
    dates = pd.date_range("2025-01-06", periods=3)
    observed = pd.DataFrame({"PSX": [125, 0, 135], "DFM": [100, 130, 95]}, index=dates)
    expected = pd.DataFrame({"DFM": 100, "PSX": 100}, index=dates)
    result = account_for_volume(
        observed,
        expected,
        target="PSX",
        closure_date=date(2025, 1, 7),
        before=[date(2025, 1, 6)],
        after=[date(2025, 1, 8)],
        currency="USD",
    )
    assert result.expected_closed_day == 100
    assert result.before == 25
    assert result.after == 35
    assert result.other_markets == {"DFM": 25}
    assert result.unrecovered == 15
    assert result.currency == "USD"


class AccountingParameters(TypedDict):
    target: str
    closure_date: date
    before: list[date]
    after: list[date]
    currency: str


def test_accounting_requires_explicit_zero_for_the_closed_market() -> None:
    dates = pd.date_range("2025-01-06", periods=3)
    expected = pd.DataFrame({"PSX": 100}, index=dates)
    params: AccountingParameters = {
        "target": "PSX",
        "closure_date": date(2025, 1, 7),
        "before": [date(2025, 1, 6)],
        "after": [date(2025, 1, 8)],
        "currency": "USD",
    }
    with pytest.raises(ValueError, match="zero observed"):
        account_for_volume(expected, expected, **params)
    missing = expected.astype(float)
    missing.iloc[1, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        account_for_volume(missing, expected, **params)
