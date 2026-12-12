from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import expm1, isfinite

import pandas as pd

from .multiple import holm_adjust


@dataclass(frozen=True, slots=True)
class ResultInput:
    case: str
    method: str
    log_effect: float
    log_interval: tuple[float, float]
    p_value: float
    checks: Mapping[str, bool | None]

    def __post_init__(self) -> None:
        lower, upper = self.log_interval
        if not all(isfinite(value) for value in (self.log_effect, lower, upper)):
            raise ValueError("Estimate and interval must be finite")
        if lower > self.log_effect or upper < self.log_effect:
            raise ValueError("The interval must contain the estimate")


def results_table(estimates: Sequence[ResultInput], alpha: float = 0.05) -> pd.DataFrame:
    if not isfinite(alpha) or alpha <= 0 or alpha >= 1:
        raise ValueError("Alpha must lie between zero and one")
    p_values = {(row.case, row.method): row.p_value for row in estimates}
    if len(p_values) != len(estimates):
        raise ValueError("Use one estimate for each case and method pair")
    adjusted = holm_adjust(p_values)
    rows = []
    for estimate in estimates:
        failed = [name for name, result in estimate.checks.items() if result is False]
        unavailable = [name for name, result in estimate.checks.items() if result is None]
        status = "passed"
        if unavailable or not estimate.checks:
            status = "inconclusive"
        if failed:
            status = "failed"
        corrected = adjusted[estimate.case, estimate.method]
        lower, upper = estimate.log_interval
        rows.append(
            {
                "case": estimate.case,
                "method": estimate.method,
                "effect_percent": 100 * expm1(estimate.log_effect),
                "lower_95_percent": 100 * expm1(lower),
                "upper_95_percent": 100 * expm1(upper),
                "p_value": estimate.p_value,
                "holm_p_value": corrected,
                "holm_reject": corrected <= alpha,
                "check_status": status,
                "failed_checks": ", ".join(failed),
                "unavailable_checks": ", ".join(unavailable),
            }
        )
    return pd.DataFrame(
        rows,
        columns=[
            "case",
            "method",
            "effect_percent",
            "lower_95_percent",
            "upper_95_percent",
            "p_value",
            "holm_p_value",
            "holm_reject",
            "check_status",
            "failed_checks",
            "unavailable_checks",
        ],
    )
