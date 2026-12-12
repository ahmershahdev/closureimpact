import numpy as np
import pandas as pd
import pytest

from closureimpact.estimators.synthetic import SyntheticControl


def test_synthetic_control_learns_weights_before_event_and_recovers_shock() -> None:
    dates = pd.bdate_range("2025-01-02", periods=50)
    time = np.arange(len(dates))
    saudi = 16 + 0.2 * np.sin(time / 2)
    dubai = 18 + 0.15 * np.cos(time / 3)
    controls = pd.DataFrame({"TADAWUL": np.exp(saudi), "DFM": np.exp(dubai)}, index=dates)
    target_log = 2 + 0.25 * saudi + 0.75 * dubai
    target_log[39:42] -= 0.07
    target_log[43:46] += 0.21
    target = pd.Series(np.exp(target_log), index=dates)
    fitted = SyntheticControl().fit(target, dates[42].date(), donors=controls)

    assert fitted.weights() == pytest.approx({"TADAWUL": 0.25, "DFM": 0.75}, abs=1e-5)
    assert fitted.effect("before") == pytest.approx(-0.07, abs=1e-5)
    assert fitted.effect() == pytest.approx(0.21, abs=1e-5)
    assert fitted.interval() == pytest.approx((0.21, 0.21), abs=1e-5)
    assert fitted.diagnostics()["calibration_rmse"] == pytest.approx(0.0, abs=1e-5)


def test_single_donor_has_unit_weight() -> None:
    dates = pd.bdate_range("2025-01-02", periods=40)
    target = pd.Series(100.0, index=dates)
    donors = pd.DataFrame({"DFM": target})
    fitted = SyntheticControl().fit(target, dates[35].date(), donors=donors)
    assert fitted.weights() == {"DFM": 1.0}
    assert fitted.effect() == 0
