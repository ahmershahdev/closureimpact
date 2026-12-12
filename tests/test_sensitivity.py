import pytest

from closureimpact.checks.sensitivity import assess_confounding


def test_confounding_uses_an_absolute_bias_in_either_direction() -> None:
    result = assess_confounding(0.25, (0.10, 0.40), prevalence_imbalance=0.2, log_volume_shift=0.4)
    assert result.max_absolute_bias == pytest.approx(0.08)
    assert result.widened_interval == pytest.approx((0.02, 0.48))
    assert result.bias_to_include_zero == 0.10
    assert result.direction_holds
    crossing = assess_confounding(
        -0.25, (-0.40, -0.10), prevalence_imbalance=0.4, log_volume_shift=-0.4
    )
    assert crossing.widened_interval == pytest.approx((-0.56, 0.06))
    assert crossing.bias_to_include_zero == 0.10
    assert not crossing.direction_holds


def test_uncertain_effect_already_contains_zero() -> None:
    result = assess_confounding(0.02, (-0.1, 0.1), prevalence_imbalance=0.0, log_volume_shift=1.0)
    assert result.bias_to_include_zero == 0
    assert not result.direction_holds


@pytest.mark.parametrize(
    ("interval", "imbalance", "shift", "reason"),
    [
        ((0.3, 0.4), 0.1, 1.0, "contain"),
        ((0.0, 0.4), -0.1, 1.0, "imbalance"),
        ((0.0, 0.4), 1.0, float("nan"), "finite"),
    ],
)
def test_sensitivity_rejects_invalid_inputs(
    interval: tuple[float, float], imbalance: float, shift: float, reason: str
) -> None:
    with pytest.raises(ValueError, match=reason):
        assess_confounding(0.2, interval, prevalence_imbalance=imbalance, log_volume_shift=shift)
