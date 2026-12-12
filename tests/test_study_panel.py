from hashlib import sha256
from pathlib import Path

import pandas as pd
import pytest

from closureimpact.closures import Exchange, load_register
from closureimpact.data.study import load_study


def _manifest(tmp_path: Path, *, authorized: bool = True) -> Path:
    source = "https://example.org/terms"
    manifest = tmp_path / "study.toml"
    markets = ["PSX", "TADAWUL", "DFM", "QSE"]
    config = ["start = 2024-02-29", "end = 2025-04-04"]
    dates = pd.date_range("2024-02-29", "2025-04-04")
    for market in markets:
        closed = (
            ["2024-03-03", "2025-03-30", "2025-03-31", "2025-04-01", "2025-04-02", "2025-04-03"]
            if market == "QSE"
            else []
        )
        closed.extend(event.date.isoformat() for event in load_register(Exchange(market)))
        open_dates = [
            int(day.weekday() not in ({4, 5} if market in ("QSE", "TADAWUL") else {5, 6}))
            * int(day.date().isoformat() not in closed)
            for day in dates
        ]
        pd.DataFrame({"date": dates, "is_open": open_dates}).to_csv(
            tmp_path / f"{market}-calendar.csv", index=False
        )
        (tmp_path / f"{market}-volume.csv").write_text(
            "date,volume\n2024-02-29,210\n2024-03-04,0\n", encoding="utf-8"
        )
        config.append(f"""
[markets.{market}]
volume = "{market}-volume.csv"
calendar = "{market}-calendar.csv"
segment = "Cash equities"
unit = "shares"
source_url = "{source}"
calendar_source_url = "{source}"
terms_url = "{source}"
permission_reference = "Private synthetic fixture"
authorized = {str(authorized).lower()}
""")
    manifest.write_text("\n".join(config), encoding="utf-8")
    return manifest


def test_audit_four_markets_and_preserve_missing_sessions(tmp_path: Path) -> None:
    study = load_study(_manifest(tmp_path))
    assert set(study.provenance) == {"PSX", "TADAWUL", "DFM", "QSE"}
    assert not study.panel.scheduled.at[pd.Timestamp("2024-03-03"), "QSE"]
    assert not study.panel.missing.at[pd.Timestamp("2024-03-03"), "QSE"]
    assert study.panel.missing.at[pd.Timestamp("2024-03-05"), "QSE"]
    assert study.panel.volume.at[pd.Timestamp("2024-03-04"), "QSE"] == 0
    assert study.provenance["QSE"]["zero_volume_sessions"] == 1
    assert (
        study.provenance["QSE"]["volume_sha256"]
        == sha256((tmp_path / "QSE-volume.csv").read_bytes()).hexdigest()
    )
    assert "permission_reference" not in study.provenance["QSE"]


def test_audit_rejects_unauthorized_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="authorization"):
        load_study(_manifest(tmp_path, authorized=False))


def test_audit_rejects_incomplete_calendar_and_positive_closed_volume(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    path = tmp_path / "QSE-calendar.csv"
    raw = path.read_text(encoding="utf-8")
    path.write_text(raw.replace("2024-03-03,0\n", ""), encoding="utf-8")
    with pytest.raises(ValueError, match="cover every manifest date"):
        load_study(manifest)
    path.write_text(raw, encoding="utf-8")
    (tmp_path / "QSE-volume.csv").write_text("date,volume\n2024-03-03,125\n", encoding="utf-8")
    with pytest.raises(ValueError, match="positive volume"):
        load_study(manifest)


def test_manifest_input_paths_stay_in_study_directory(tmp_path: Path) -> None:
    manifest = _manifest(tmp_path)
    config = manifest.read_text(encoding="utf-8")
    manifest.write_text(config.replace("PSX-volume.csv", "../PSX-volume.csv"), encoding="utf-8")
    with pytest.raises(ValueError, match="inside the study directory"):
        load_study(manifest)
