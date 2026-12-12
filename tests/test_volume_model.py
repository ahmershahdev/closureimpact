import numpy as np
import pandas as pd
import pytest

from closureimpact.volume_model import ProbabilisticVolume


def test_lognormal_model_calibrates_on_later_simulated_sessions() -> None:
    dates = pd.bdate_range("2020-01-01", periods=600)
    log_volume = 17.0 + 0.0003 * np.arange(len(dates))
    log_volume += dates.day_of_week.to_numpy(dtype=float) * 0.03
    log_volume += np.random.default_rng(512).normal(0, 0.12, len(dates))
    observed = pd.Series(np.exp(log_volume), index=dates)
    model = ProbabilisticVolume().fit(observed.iloc[:420])
    held_out = observed.iloc[420:]
    scores = model.calibrate(held_out)
    assert [score.nominal for score in scores] == [0.5, 0.8, 0.95]
    assert all(abs(score.nominal - score.empirical) < 0.1 for score in scores)
    assert all(score.sessions == 180 for score in scores)
    shifted = model.calibrate(held_out * 3, levels=(0.8,))[0]
    assert shifted.empirical == 0
    assert shifted.p_value < 0.001
    with pytest.raises(ValueError, match="after training"):
        model.calibrate(observed.iloc[400:])
    with pytest.raises(ValueError, match="coverage"):
        model.calibrate(held_out, levels=(1.0,))


def test_model_requires_enough_training_facts() -> None:
    observed = pd.Series(50.0, index=pd.bdate_range("2021-01-01", periods=5))
    with pytest.raises(ValueError, match="ten"):
        ProbabilisticVolume().fit(observed)
