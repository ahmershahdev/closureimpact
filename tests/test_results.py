from pathlib import Path

import pandas as pd
import pytest

from closureimpact.checks.results import ResultInput, results_table
from closureimpact.robustness import demo_results, psx_results


def test_table_preserves_failed_and_unavailable_checks_and_corrects_family() -> None:
    rows = [
        ResultInput("a", "Event study", 0.2, (0.02, 0.4), 0.02, {"placebo": False}),
        ResultInput("b", "Event study", 0.0, (-0.1, 0.1), 0.03, {"donors": None}),
    ]
    table = results_table(rows)
    assert table["check_status"].tolist() == ["failed", "inconclusive"]
    assert table["failed_checks"].tolist() == ["placebo", ""]
    assert table["unavailable_checks"].tolist() == ["", "donors"]
    assert table["holm_p_value"].tolist() == pytest.approx([0.04, 0.04])
    assert table["holm_reject"].tolist() == [True, True]
    with pytest.raises(ValueError, match="one estimate"):
        results_table([rows[0], rows[0]])


def test_demo_flags_contaminated_comparison_and_keeps_every_method() -> None:
    table = demo_results()
    assert len(table) == 6
    assert table["method"].nunique() == 3
    assert (table["holm_p_value"] >= table["p_value"]).all()
    shock = table[table["case"].eq("Simulated donor shock")]
    assert shock["failed_checks"].str.contains("placebo exchanges").sum() == 2
    assert "passed" in table["check_status"].tolist()


def test_real_case_marks_coverage_limits_for_fixture(tmp_path: Path) -> None:
    path = tmp_path / "ready.csv"
    dates = pd.bdate_range("2022-10-07", "2022-11-14").drop([pd.Timestamp("2022-11-09")])
    path.write_text(
        "date,volume\n" + "\n".join(f"{day.date()},120" for day in dates), encoding="utf-8"
    )
    table = psx_results(path)
    assert table["check_status"].tolist() == ["failed"]
    assert table["failed_checks"].tolist() == ["unmeasured confounding"]
    assert table["unavailable_checks"].tolist() == [
        "placebo dates, placebo exchanges, volume calibration"
    ]


def test_result_table_applies_the_prespecified_significance_level() -> None:
    rows = [ResultInput("case", "Event study", 0.1, (0.0, 0.2), 0.05, {"test": True})]
    assert results_table(rows)["holm_reject"].tolist() == [True]
