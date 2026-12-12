from pathlib import Path

import pandas as pd
import pytest

from closureimpact.__main__ import estimate_iqbal_day
from closureimpact.data.psx import PSXLoader


def test_psx_study_from_local_fixture(tmp_path: Path) -> None:
    path = tmp_path / "market.csv"
    dates = pd.bdate_range("2022-10-07", "2022-11-14").drop([pd.Timestamp("2022-11-09")])
    rows = ["date,volume", *[f"{day.date()},105" for day in dates]]
    path.write_text("\n".join(rows), encoding="utf-8")
    result = estimate_iqbal_day(path)
    assert result["exchange"] == "PSX"
    assert isinstance(result["after"], dict)
    assert result["after"]["percent_difference"] == pytest.approx(0, abs=1e-10)

    path.write_text("\n".join(rows[:-1]), encoding="utf-8")
    with pytest.raises(ValueError, match="2022-11-14"):
        estimate_iqbal_day(path)

    path.write_text("\n".join([*rows, "2022-11-09,230"]), encoding="utf-8")
    with pytest.raises(ValueError, match="documented closure"):
        estimate_iqbal_day(path)


@pytest.mark.parametrize(
    ("contents", "error"),
    [
        ("date,value\n2022-11-08,150", "columns"),
        ("date,volume\n08-11-2022,150", "trading dates"),
        ("date,volume\n2022-11-08,150\n2022-11-08,150", "Duplicate"),
        ("date,volume\n2022-11-08,-10", "nonnegative"),
    ],
)
def test_psx_loader_rejects_bad_local_exports(tmp_path: Path, contents: str, error: str) -> None:
    path = tmp_path / "market.csv"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        PSXLoader().load(path)
