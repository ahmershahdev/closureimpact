from datetime import date

import numpy as np
import pandas as pd
import pytest

from closureimpact.estimators.comparison import DifferenceInDifferences


def test_difference_in_differences_recovers_effect_despite_common_trend() -> None:
    sessions = pd.bdate_range("2024-01-01", periods=55)
    event = sessions[41]
    dates = sessions.drop([event])
    common = 0.013 * np.arange(len(dates))
    target = pd.Series(np.exp(18 + common), index=dates)
    donor = pd.DataFrame({"DFM": np.exp(20 + common), "TADAWUL": np.exp(16 + common)}, index=dates)
    target.iloc[38:41] *= np.exp(0.05)
    target.iloc[41:44] *= np.exp(0.25)
    estimator = DifferenceInDifferences().fit(target, event.date(), donors=donor)
    assert estimator.effect("before") == pytest.approx(0.05)
    assert estimator.effect() == pytest.approx(0.25)
    assert estimator.interval() == pytest.approx((0.25, 0.25))
    assert estimator.diagnostics()["pretrend_p_value"] == 1.0


def test_pretrend_flags_unbalanced_growth() -> None:
    dates = pd.bdate_range("2024-01-01", periods=45)
    target = pd.Series(np.exp(15 + 0.05 * np.arange(len(dates))), index=dates)
    donor = pd.DataFrame({"DFM": 1_000_000.0}, index=dates)
    estimator = DifferenceInDifferences().fit(target, dates[37].date(), donors=donor)
    assert estimator.diagnostics()["pretrend_rejected_at_05"] == 1


def test_missing_donor_observation_is_reported() -> None:
    dates = pd.bdate_range("2024-01-01", periods=45)
    target = pd.Series(5_000.0, index=dates)
    donor = pd.DataFrame({"DFM": 10_000.0}, index=dates)
    donor.iloc[39, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        DifferenceInDifferences().fit(target, dates[37].date(), donors=donor)
    with pytest.raises(ValueError, match="distinct"):
        DifferenceInDifferences().fit(target, date(2024, 2, 22), donors=donor.iloc[:, :0])
    with pytest.raises(ValueError, match="Insufficient"):
        DifferenceInDifferences().fit(target, dates[-1].date(), donors=donor)
