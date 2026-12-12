from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("provider", "domain"),
    [
        ("PSX", "psx.com.pk"),
        ("Business Recorder", "brecorder.com"),
        ("Karandaaz", "karandaaz.com.pk"),
        ("Saudi Exchange", "saudiexchange.sa"),
        ("DFM", "dfm.ae"),
        ("QSE", "qe.com.qa"),
    ],
)
def test_documented_provider_has_use_guidance_and_source(provider: str, domain: str) -> None:
    policy = (Path(__file__).parents[1] / "docs" / "data.md").read_text(encoding="utf-8")
    row = next(line for line in policy.splitlines() if line.startswith(f"| {provider} |"))
    assert domain in row
    assert row.count("|") == 4
