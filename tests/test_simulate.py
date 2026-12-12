import numpy as np
import pandas as pd
import pytest

from closureimpact.simulate import simulate_closure


def test_simulation_exposes_closure_holidays_and_truth() -> None:
    case = simulate_closure(pre_log_effect=-0.1, post_log_effect=0.25)
    pd.testing.assert_series_equal(
        case.volume,
        simulate_closure(
            pre_log_effect=-0.1,
            post_log_effect=0.25,
        ).volume,
    )
    date = pd.Timestamp(case.closure_date)
    assert date not in case.volume
    assert date in case.counterfactual
    assert not case.counterfactual.index.isin(pd.to_datetime(case.holidays)).any()
    assert isinstance(case.volume.index, pd.DatetimeIndex)
    assert (case.volume.index.day_of_week < 5).all()
    ratio = case.volume / case.counterfactual.reindex(case.volume.index)
    np.testing.assert_allclose(ratio.loc[:date].tail(3), np.exp(-0.1), atol=1e-12)
    np.testing.assert_allclose(ratio.loc[date:].head(3), np.exp(0.25), atol=1e-12)
    assert (ratio.sub(1).abs() > 1e-10).sum() == 6


@pytest.mark.parametrize("window", [0, 25])
def test_simulation_rejects_impossible_windows(window: int) -> None:
    with pytest.raises(ValueError, match="window"):
        simulate_closure(window=window)


def test_simulation_rejects_nonfinite_effect() -> None:
    with pytest.raises(ValueError, match="finite"):
        simulate_closure(post_log_effect=float("inf"))
