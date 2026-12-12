from pathlib import Path

import pandas as pd

from closureimpact.report import build_report


def test_report_builds_from_simulated_data(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    path = build_report(repo, tmp_path)
    assert path == tmp_path / "report" / "index.html"
    assert "Market closures and trading volume" in path.read_text(encoding="utf-8")
    image = path.parent / "figures" / "simulations.png"
    assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    table = pd.read_csv(image.with_suffix(".csv"))
    assert len(table) == 6
    assert "failed" in table["check_status"].tolist()
    assert not (image.parent / "psx.csv").exists()

    limits = path.parent / "limitations" / "index.html"
    assert "A wide range leaves the direction uncertain" in limits.read_text(encoding="utf-8")

    cases = path.parent / "case-studies" / "index.html"
    assert "Download the benchmark preview" in cases.read_text(encoding="utf-8")
    truth = pd.read_csv(path.parent / "benchmark" / "truth.csv")
    assert truth["seed"].nunique() == 2
    assert "Synthetic case" in (
        path.parent / "benchmark" / "cases" / "donor-shock" / "index.html"
    ).read_text(encoding="utf-8")

    roadmap = (path.parent / "roadmap" / "index.html").read_text(encoding="utf-8")
    software, empirical = roadmap.split('id="m6-empirical-multi-market-study"', maxsplit=1)
    assert "Build reproducible case studies" in software
    assert "Deferred at project close" in empirical
    assert "The multi-year empirical comparison was not run" in empirical
    assert "closureimpact/issues/28" in empirical
