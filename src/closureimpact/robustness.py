from __future__ import annotations

import argparse
from math import log1p
from pathlib import Path
from typing import BinaryIO

import numpy as np
import pandas as pd

from closureimpact.checks.placebos import leave_one_donor_out, placebo_dates, placebo_exchanges
from closureimpact.checks.results import ResultInput, results_table
from closureimpact.checks.sensitivity import assess_confounding
from closureimpact.estimators.comparison import DifferenceInDifferences
from closureimpact.estimators.event_study import EventStudy, WindowEstimator
from closureimpact.estimators.synthetic import SyntheticControl
from closureimpact.psx_study import PSX_EVENT_DATE, load_iqbal_volume
from closureimpact.simulate import simulate_closure
from closureimpact.volume_model import ProbabilisticVolume


def _sensitive_direction(estimator: WindowEstimator) -> bool:
    return assess_confounding(
        estimator.effect(),
        estimator.interval(),
        prevalence_imbalance=0.25,
        log_volume_shift=log1p(0.25),
    ).direction_holds


def _result(
    name: str,
    method: str,
    estimator: WindowEstimator,
    checks: dict[str, bool | None],
) -> ResultInput:
    return ResultInput(
        name,
        method,
        estimator.effect(),
        estimator.interval(),
        estimator.p_value(),
        {**checks, "unmeasured confounding": _sensitive_direction(estimator)},
    )


def _demo_case(name: str, donor_shock: float) -> list[ResultInput]:
    case = simulate_closure()
    event = case.closure_date
    rng = np.random.default_rng(677)
    baseline = case.counterfactual
    dfm: pd.Series[float] = baseline * np.exp(rng.normal(0, 0.025, len(baseline)))
    tadawul: pd.Series[float] = baseline * np.exp(rng.normal(0, 0.025, len(baseline)))
    following = tadawul.index > pd.Timestamp(event)
    tadawul.loc[following] *= np.exp(donor_shock)
    donors = pd.DataFrame({"DFM": dfm, "TADAWUL": tadawul})

    single = EventStudy().fit(case.volume, event)
    dates = placebo_dates(case.volume, event)
    placebo_rank = dates.rank_p_value
    date_ok = None if placebo_rank is None or len(dates.effects) < 9 else placebo_rank <= 0.10
    calibration = (
        ProbabilisticVolume()
        .fit(case.volume.iloc[:45])
        .calibrate(case.volume.iloc[45:75], levels=(0.8,))[0]
    )
    baseline_checks = {"placebo dates": date_ok, "volume calibration": calibration.p_value >= 0.05}
    rows = [_result(name, "Event study", single, baseline_checks)]

    for factory, label in (
        (DifferenceInDifferences, "Difference-in-differences"),
        (SyntheticControl, "Synthetic control"),
    ):
        estimate = factory().fit(case.volume, event, donors=donors)
        exchange_check = placebo_exchanges(
            {"DFM": dfm, "TADAWUL": tadawul}, event, estimate.effect()
        )
        removed = leave_one_donor_out(factory, case.volume, event, donors)
        checks: dict[str, bool | None] = {
            **baseline_checks,
            "placebo exchanges": max(map(abs, exchange_check.effects.values()))
            < abs(estimate.effect()),
            "leave one donor out": max(abs(value - estimate.effect()) for value in removed.values())
            <= 0.10,
        }
        if isinstance(estimate, DifferenceInDifferences):
            checks["pre-trend"] = estimate.diagnostics()["pretrend_p_value"] >= 0.05
        else:
            checks["held-out donor fit"] = estimate.diagnostics()["calibration_rmse"] <= 0.10
        rows.append(_result(name, label, estimate, checks))
    return rows


def demo_results() -> pd.DataFrame:
    return results_table(
        [*_demo_case("Simulated rebound", 0.0), *_demo_case("Simulated donor shock", 0.35)]
    )


def psx_results(path: Path | BinaryIO) -> pd.DataFrame:
    volume = load_iqbal_volume(path)
    fitted = EventStudy().fit(volume, PSX_EVENT_DATE)
    placebo = placebo_dates(volume, PSX_EVENT_DATE)
    rank = placebo.rank_p_value
    checks: dict[str, bool | None] = {
        "placebo dates": None if rank is None or len(placebo.effects) < 9 else rank <= 0.10,
        "placebo exchanges": None,
        "volume calibration": None,
    }
    return results_table([_result("PSX Iqbal Day 2022", "Event study", fitted, checks)])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Print closure results and robustness checks as CSV"
    )
    parser.add_argument(
        "--psx-csv", type=Path, help="Run the PSX case with an authorized local CSV"
    )
    args = parser.parse_args()
    try:
        table = demo_results() if args.psx_csv is None else psx_results(args.psx_csv)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(table.to_csv(index=False), end="")


if __name__ == "__main__":
    main()
