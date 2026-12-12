import sys
from pathlib import Path

import pandas as pd
import pytest

from closureimpact.benchmark import build_benchmark, main, score_predictions


def test_benchmark_reproduces_and_reports_known_effects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    scores = build_benchmark(first, replications=2)
    build_benchmark(second, replications=2)
    for filename in (
        "truth.csv",
        "observations.csv",
        "predictions.csv",
        "scores.csv",
        "manifest.json",
    ):
        assert (first / filename).read_bytes() == (second / filename).read_bytes()
    assert scores["estimates"].eq(2).all()
    stable = scores.loc[scores["scenario"] != "donor-shock"]
    assert stable["rmse_log"].max() < 0.07
    fitted = pd.read_csv(first / "predictions.csv")
    shocked = fitted.loc[fitted["scenario"] == "donor-shock"]
    assert shocked["failed_checks"].str.contains("closure-day donor anomalies").all()
    assert (first / "cases" / "surprise-decline.md").is_file()
    scored = tmp_path / "scored.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "benchmark",
            "score",
            str(first / "truth.csv"),
            str(first / "predictions.csv"),
            "--output",
            str(scored),
        ],
    )
    main()
    regenerated = pd.read_csv(scored, keep_default_na=False)
    assert set(regenerated["scenario"]) == {
        "null",
        "planned-rebound",
        "surprise-decline",
        "donor-shock",
    }
    assert regenerated["estimates"].eq(2).all()


def test_scoring_reports_missing_predictions_and_rejects_unknown_cases() -> None:
    truth = pd.DataFrame(
        {
            "scenario": ["null", "null"],
            "seed": [1, 2],
            "horizon": [3, 3],
            "true_log_effect": [0.0, 0.0],
        }
    )
    fitted = pd.DataFrame(
        {
            "scenario": ["null"],
            "seed": [1],
            "horizon": [3],
            "method": ["other"],
            "estimate_log": [0.1],
            "lower_95_log": [0.05],
            "upper_95_log": [0.2],
        }
    )
    summary = score_predictions(truth, fitted).iloc[0]
    assert summary["expected"] == 2
    assert summary["estimates"] == 1
    assert summary["coverage_95"] == 0
    assert summary["rmse_log"] == pytest.approx(0.1)
    fitted["seed"] = 9
    with pytest.raises(ValueError, match="match the truth"):
        score_predictions(truth, fitted)
