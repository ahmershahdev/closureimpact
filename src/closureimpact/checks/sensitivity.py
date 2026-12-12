from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class ConfoundingSensitivity:
    max_absolute_bias: float
    widened_interval: tuple[float, float]
    bias_to_include_zero: float

    @property
    def direction_holds(self) -> bool:
        lower, upper = self.widened_interval
        return lower > 0 or upper < 0


def assess_confounding(
    effect: float,
    interval: tuple[float, float],
    *,
    prevalence_imbalance: float,
    log_volume_shift: float,
) -> ConfoundingSensitivity:
    lower, upper = interval
    if not all(
        isfinite(value) for value in (effect, lower, upper, prevalence_imbalance, log_volume_shift)
    ):
        raise ValueError("Use finite effects, limits and sensitivity parameters")
    if lower > effect or upper < effect:
        raise ValueError("The interval must contain the estimate")
    if prevalence_imbalance < 0 or prevalence_imbalance > 2:
        raise ValueError("Absolute prevalence imbalance must be between zero and two")
    bias = prevalence_imbalance * abs(log_volume_shift)
    tipping = max(lower, -upper, 0)
    return ConfoundingSensitivity(bias, (lower - bias, upper + bias), tipping)
