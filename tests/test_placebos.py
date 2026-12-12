from datetime import timedelta

import pandas as pd
import pytest

from closureimpact.checks.placebos import leave_one_donor_out, placebo_dates, placebo_exchanges
from closureimpact.estimators.comparison import DifferenceInDifferences
from closureimpact.simulate import simulate_closure


def test_date_placebos_match_weekday_and_end_before_real_event_window() -> None:
    case = simulate_closure(noise=0)
    output = placebo_dates(case.volume, case.closure_date)
    assert len(output.effects) >= 8
    assert output.rank_p_value == pytest.approx(1 / (len(output.effects) + 1))
    assert all(abs(effect) < 1e-10 for effect in output.effects.values())
    for sample_date in pd.to_datetime(list(output.effects)):
        assert sample_date.day_of_week == case.closure_date.weekday()
        assert sample_date.date() <= case.closure_date - timedelta(days=7)
    excluded = next(iter(output.effects))
    reduced = placebo_dates(
        case.volume, case.closure_date, exclusions=[pd.Timestamp(excluded).date()]
    )
    assert excluded not in reduced.effects


def test_exchange_placebos_require_an_observed_open_day() -> None:
    case = simulate_closure(noise=0)
    output = placebo_exchanges({"donor": case.counterfactual}, case.closure_date, 0.2)
    assert output.effects["donor"] == pytest.approx(0, abs=1e-10)
    assert output.rank_p_value == 0.5
    assert placebo_exchanges({}, case.closure_date, 0.2).rank_p_value is None
    with pytest.raises(ValueError, match="positive observation"):
        placebo_exchanges({"closed": case.volume}, case.closure_date, 0.2)
    with pytest.raises(ValueError, match="finite"):
        placebo_exchanges({}, case.closure_date, float("nan"))


def test_leave_one_out_refits_with_each_remaining_donor() -> None:
    case = simulate_closure(noise=0)
    donors = pd.DataFrame({"first": case.counterfactual * 2, "second": case.counterfactual * 3})
    effects = leave_one_donor_out(DifferenceInDifferences, case.volume, case.closure_date, donors)
    assert effects == pytest.approx({"first": case.post_log_effect, "second": case.post_log_effect})
    assert not leave_one_donor_out(
        DifferenceInDifferences, case.volume, case.closure_date, donors[["first"]]
    )
