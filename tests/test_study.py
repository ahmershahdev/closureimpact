from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from closureimpact.closures import Closure, ClosureKind, Exchange
from closureimpact.data.panel import MarketPanel
from closureimpact.data.study import StudyPanel
from closureimpact.study import analyze, write_study


def _study() -> StudyPanel:
    dates = pd.bdate_range("2023-01-02", "2024-02-15")
    common = np.exp(10 + 0.001 * np.arange(len(dates)) + 0.01 * np.sin(np.arange(len(dates))))
    names = ["PSX", "DFM", "QSE"]
    volume = pd.DataFrame(
        {name: common * scale for scale, name in enumerate(names, 1)}, index=dates
    )
    schedule = pd.DataFrame(True, index=dates, columns=names)
    events = []
    for first, duration, kind, effect in (
        (date(2023, 4, 3), 2, ClosureKind.PLANNED, 0.20),
        (date(2023, 8, 14), 1, ClosureKind.SURPRISE, -0.12),
        (date(2023, 12, 11), 1, ClosureKind.PLANNED, 0.0),
    ):
        last = first + timedelta(days=duration - 1)
        closed = dates[(dates >= pd.Timestamp(first)) & (dates <= pd.Timestamp(last))]
        for day in closed:
            events.append(
                Closure(
                    Exchange.PSX,
                    day.date(),
                    first - timedelta(days=4 if duration == 2 else 1),
                    f"Notice {first}",
                    kind,
                    "https://example.org/notice",
                )
            )
        schedule.loc[closed, "PSX"] = False
        volume.loc[dates[dates > pd.Timestamp(last)][:10], "PSX"] *= np.exp(effect)
        if duration == 2:
            volume.loc[closed, "DFM"] *= np.exp(0.7)
        if first.month == 12:
            schedule.loc[closed, ["DFM", "QSE"]] = False

    return StudyPanel(MarketPanel(volume.where(schedule), schedule), tuple(events), {})


def test_analyze_episodes_horizons_and_donor_spillover(tmp_path: Path) -> None:
    output = write_study(_study(), tmp_path)
    assert output.episodes["closed_sessions"].tolist() == [2, 1, 1]
    assert set(output.comparisons["horizon"]) == {3, 10}
    assert len(output.comparisons) == 8
    planned = output.comparisons.loc[output.comparisons["case"] == "PSX-2023-04-03"]
    assert planned["effect_percent"].tolist() == pytest.approx([100 * np.expm1(0.20)] * 4)
    assert planned["failed_checks"].str.contains("closure-day donor anomalies").all()
    spillover = output.spillovers.loc[output.spillovers["donor"] == "DFM"].iloc[0]
    assert spillover["effect_percent"] > 95
    assert spillover["holm_p_value"] < 0.05
    assert output.notice_groups.groupby("kind")["episodes"].sum().to_dict() == {
        "planned": 4,
        "surprise": 4,
    }
    assert output.unavailable["reason"].str.contains("No comparison exchange").any()
    assert (tmp_path / "provenance.json").is_file()


def test_empty_study_has_schema() -> None:
    data = _study()
    output = analyze(StudyPanel(data.panel, (), {}))
    assert output.episodes.empty
    assert output.comparisons.empty
    assert "holm_p_value" in output.spillovers


def test_output_requires_a_named_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="named output directory"):
        write_study(_study(), tmp_path / "..")
