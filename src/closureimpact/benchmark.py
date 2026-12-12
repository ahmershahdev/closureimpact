from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import timedelta
from math import expm1
from pathlib import Path

import numpy as np
import pandas as pd

from closureimpact._paths import data_file, output_directory
from closureimpact.closures import Closure, ClosureKind, Exchange
from closureimpact.data.panel import MarketPanel
from closureimpact.data.study import StudyPanel
from closureimpact.study import HORIZONS, analyze


@dataclass(frozen=True, slots=True)
class Scenario:
    name: str
    kind: ClosureKind
    notice_days: int
    post_effect: float
    donor_shock: float = 0.0


SCENARIOS = (
    Scenario("null", ClosureKind.PLANNED, 7, 0.0),
    Scenario("planned-rebound", ClosureKind.PLANNED, 7, 0.20),
    Scenario("surprise-decline", ClosureKind.SURPRISE, 1, -0.15),
    Scenario("donor-shock", ClosureKind.SURPRISE, 1, 0.20, 0.35),
)
SEED = 817
VERSION = "1"
KEYS = ["scenario", "seed", "horizon"]
PREDICTION_COLUMNS = [*KEYS, "method", "estimate_log", "lower_95_log", "upper_95_log"]


def simulate_panel(scenario: Scenario, seed: int) -> StudyPanel:
    dates = pd.date_range("2020-01-06", periods=175, name="date")
    weekday = dates.day_of_week.to_numpy()
    weekdays = np.array([-0.10, -0.04, 0.0, 0.05, 0.09, 0.0, -0.10])
    shares = 11 + 0.002 * np.arange(len(dates)) + weekdays[weekday]
    rng = np.random.default_rng(seed)
    shares += rng.normal(0.0, 0.055, len(dates))
    calendar = pd.DataFrame(
        {
            Exchange.PSX.value: weekday < 5,
            Exchange.DFM.value: weekday < 5,
            Exchange.TADAWUL.value: (weekday < 4) | (weekday == 6),
            Exchange.QSE.value: (weekday < 4) | (weekday == 6),
        },
        index=dates,
    )
    log_volume = pd.DataFrame(
        {
            market: shares + offset * 0.13 + rng.normal(0.0, 0.025, len(dates))
            for offset, market in enumerate(calendar.columns)
        },
        index=dates,
    )
    shared = dates[calendar.all(axis=1)]
    event = shared[65]
    follow_up = shared[66 : 66 + max(HORIZONS)]
    log_volume.loc[follow_up, Exchange.PSX.value] += scenario.post_effect
    log_volume.loc[follow_up.insert(0, event), Exchange.DFM.value] += scenario.donor_shock
    calendar.at[event, Exchange.PSX.value] = False
    notice = Closure(
        Exchange.PSX,
        event.date(),
        event.date() - timedelta(days=scenario.notice_days),
        f"Synthetic benchmark: {scenario.name}",
        scenario.kind,
        "https://github.com/ahmershahdev/closureimpact/blob/main/docs/benchmark.md",
    )
    volume = pd.DataFrame(
        np.exp(log_volume.to_numpy(dtype=float)), index=dates, columns=calendar.columns
    )
    return StudyPanel(MarketPanel(volume.where(calendar), calendar), (notice,), {})


def score_predictions(truth: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    if not {*KEYS, "true_log_effect"} <= set(truth) or not set(PREDICTION_COLUMNS) <= set(
        predictions
    ):
        raise ValueError("Use the documented truth and prediction columns")
    if predictions.empty or predictions[[*KEYS, "method"]].isna().any(axis=None):
        raise ValueError("Supply predictions with scenario, seed, horizon and method")
    if truth.duplicated(KEYS).any() or predictions.duplicated([*KEYS, "method"]).any():
        raise ValueError("Supply one truth row and one prediction per method for each case")
    merged = predictions.merge(truth[[*KEYS, "true_log_effect"]], on=KEYS, how="left")
    numeric = ["estimate_log", "lower_95_log", "upper_95_log", "true_log_effect"]
    if not np.isfinite(merged[numeric].to_numpy(dtype=float)).all():
        raise ValueError("Prediction values must be finite and every case must match the truth")
    if (
        merged["lower_95_log"].gt(merged["estimate_log"])
        | merged["upper_95_log"].lt(merged["estimate_log"])
    ).any():
        raise ValueError("The interval must contain the estimate")
    merged["error"] = merged["estimate_log"] - merged["true_log_effect"]
    merged["squared_error"] = np.square(merged["error"])
    merged["covered"] = merged["true_log_effect"].between(
        merged["lower_95_log"], merged["upper_95_log"]
    )
    summaries = []
    for scenario, horizon in (
        truth[["scenario", "horizon"]].drop_duplicates().itertuples(index=False)
    ):
        expected = len(truth.loc[truth["scenario"].eq(scenario) & truth["horizon"].eq(horizon)])
        for method in sorted(predictions["method"].unique()):
            rows = merged.loc[
                merged["scenario"].eq(scenario)
                & merged["horizon"].eq(horizon)
                & merged["method"].eq(method)
            ]
            summaries.append(
                {
                    "scenario": scenario,
                    "method": method,
                    "horizon": horizon,
                    "expected": expected,
                    "estimates": len(rows),
                    "bias_log": rows["error"].mean(),
                    "rmse_log": np.sqrt(rows["squared_error"].mean()),
                    "coverage_95": rows["covered"].mean(),
                }
            )
    return pd.DataFrame(summaries)


def _case_study(scenario: Scenario, seed: int, estimates: pd.DataFrame) -> str:
    rows = [
        f"# {scenario.name.replace('-', ' ').capitalize()}",
        "",
        f"**Synthetic case.** Seed {seed}. {scenario.kind.value.capitalize()} closure with "
        f"{scenario.notice_days} days of notice. The known post-closure volume change is "
        f"{100 * expm1(scenario.post_effect):+.1f}% over both horizons.",
        "",
        "The DFM fixture has a known volume change of "
        f"{100 * expm1(scenario.donor_shock):+.1f}% during the closure "
        "and on shared follow-up sessions.",
        "",
        "| Estimator | Sessions | Estimate | 95% interval | Diagnostics |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for row in estimates.itertuples(index=False):
        rows.append(
            f"| {row.method} | {row.horizon} | {row.effect_percent:+.1f}% | "
            f"{row.lower_95_percent:+.1f}% to {row.upper_95_percent:+.1f}% | "
            f"{row.check_status} |"
        )
    rows.extend(["", "Use the benchmark observations and truth to replicate this comparison.", ""])
    return "\n".join(rows)


def build_benchmark(output: Path, *, seed: int = SEED, replications: int = 12) -> pd.DataFrame:
    if seed < 0 or replications < 1:
        raise ValueError("Supply a nonnegative seed and at least one replication")
    output = output_directory(output)
    case_dir = output_directory(output / "cases")
    observations, predictions, truth = [], [], []
    for scenario in SCENARIOS:
        for current in range(seed, seed + replications):
            study = simulate_panel(scenario, current)
            results = analyze(study)
            if current == seed:
                data_file(case_dir, f"{scenario.name}.md", ".md", exists=False).write_text(
                    _case_study(scenario, current, results.comparisons), encoding="utf-8"
                )
            for exchange in study.panel.volume:
                observations.append(
                    pd.DataFrame(
                        {
                            "scenario": scenario.name,
                            "seed": current,
                            "exchange": exchange,
                            "date": study.panel.volume.index,
                            "scheduled": study.panel.scheduled[exchange],
                            "volume": study.panel.volume[exchange],
                        }
                    )
                )
            for horizon in HORIZONS:
                truth.append(
                    {
                        "scenario": scenario.name,
                        "seed": current,
                        "horizon": horizon,
                        "closure_date": study.events[0].date,
                        "notice_days": scenario.notice_days,
                        "kind": scenario.kind.value,
                        "target": Exchange.PSX.value,
                        "true_log_effect": scenario.post_effect,
                        "shock_exchange": Exchange.DFM.value,
                        "donor_log_shock": scenario.donor_shock,
                    }
                )
            fitted = results.comparisons.copy()
            fitted["scenario"] = scenario.name
            fitted["seed"] = current
            for output_name, input_name in (
                ("estimate_log", "effect_percent"),
                ("lower_95_log", "lower_95_percent"),
                ("upper_95_log", "upper_95_percent"),
            ):
                fitted[output_name] = np.log1p(fitted[input_name].to_numpy(dtype=float) / 100)
            predictions.append(
                fitted[[*PREDICTION_COLUMNS, "check_status", "failed_checks", "unavailable_checks"]]
            )
    expected = pd.DataFrame(truth)
    fitted = pd.concat(predictions, ignore_index=True)
    summary = score_predictions(expected, fitted)
    for name, table in (
        ("observations", pd.concat(observations, ignore_index=True)),
        ("truth", expected),
        ("predictions", fitted),
        ("scores", summary),
    ):
        table.to_csv(
            data_file(output, f"{name}.csv", ".csv", exists=False),
            index=False,
            float_format="%.12g",
        )
    metadata = {
        "dataset": "ClosureImpact synthetic benchmark",
        "version": VERSION,
        "seed": seed,
        "replications_per_scenario": replications,
        "scenarios": [row.name for row in SCENARIOS],
        "observation_unit": "synthetic daily shares",
        "data_origin": "simulation",
    }
    data_file(output, "manifest.json", ".json", exists=False).write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate and score the synthetic closure benchmark"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate")
    generate.add_argument("--output", type=Path, required=True)
    generate.add_argument("--seed", type=int, default=SEED)
    generate.add_argument("--replications", type=int, default=12)
    score = commands.add_parser("score")
    score.add_argument("truth", type=Path)
    score.add_argument("predictions", type=Path)
    score.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            build_benchmark(args.output, seed=args.seed, replications=args.replications)
        else:
            truth = data_file(args.truth.parent.resolve(strict=True), args.truth.name, ".csv")
            fitted = data_file(
                args.predictions.parent.resolve(strict=True), args.predictions.name, ".csv"
            )
            output = data_file(
                args.output.parent.resolve(strict=True), args.output.name, ".csv", exists=False
            )
            score_predictions(
                pd.read_csv(truth, keep_default_na=False, na_values=[""]),
                pd.read_csv(fitted, keep_default_na=False, na_values=[""]),
            ).to_csv(output, index=False)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
