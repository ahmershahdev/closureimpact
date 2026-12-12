from datetime import date

import numpy as np
import pandas as pd
import pytest

from closureimpact.estimators.event_study import EventStudy
from closureimpact.simulate import simulate_closure


@pytest.mark.parametrize(("pre", "post"), [(0.08, 0.20), (0.0, -0.15), (-0.04, 0.0)])
def test_recovers_effect_with_weekday_trend_and_holidays(pre: float, post: float) -> None:
    case = simulate_closure(pre_log_effect=pre, post_log_effect=post, noise=0)
    fitted = EventStudy().fit(case.volume, case.closure_date)
    assert fitted.effect("before") == pytest.approx(pre, abs=1e-10)
    assert fitted.effect() == pytest.approx(post, abs=1e-10)
    assert fitted.interval() == pytest.approx((post, post), abs=1e-10)


def test_uncertainty_includes_day_to_day_noise() -> None:
    case = simulate_closure()
    fitted = EventStudy().fit(case.volume, case.closure_date)
    lower, upper = fitted.interval()
    assert lower < case.post_log_effect < upper
    assert 0.0 <= fitted.p_value() <= 1.0
    assert fitted.interval(level=0.80)[0] > lower
    assert fitted.diagnostics()["baseline_sessions"] == 20
    assert np.isfinite(fitted.diagnostics()["lag_one_residual_correlation"])
    for invalid in (0.0, 1.0, float("nan")):
        with pytest.raises(ValueError, match="level"):
            fitted.interval(level=invalid)


def test_rejects_missing_volume_and_short_history() -> None:
    case = simulate_closure()
    with pytest.raises(ValueError, match="Insufficient"):
        EventStudy(baseline_sessions=100).fit(case.volume, case.closure_date)
    with pytest.raises(ValueError, match="baseline"):
        EventStudy(baseline_sessions=4).fit(case.volume, case.closure_date)
    volume = case.volume.copy()
    volume.loc[volume.index[83]] = np.nan
    with pytest.raises(ValueError, match="finite"):
        EventStudy().fit(volume, case.closure_date)


def test_requires_unambiguous_daily_dates() -> None:
    case = simulate_closure()
    with pytest.raises(ValueError, match="sorted"):
        EventStudy().fit(case.volume.iloc[::-1], case.closure_date)
    with pytest.raises(ValueError, match="indexed"):
        EventStudy().fit(pd.Series([10.0]), date(2022, 1, 1))
    with pytest.raises(ValueError, match="timezone-free"):
        EventStudy().fit(case.volume.tz_localize("UTC"), case.closure_date)
