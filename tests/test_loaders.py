from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from closureimpact.closures import ClosureKind, Exchange, load_register
from closureimpact.data import loader_for


@pytest.mark.parametrize(
    ("exchange", "currency", "closure"),
    [
        (Exchange.PSX, "PKR", date(2022, 11, 9)),
        (Exchange.DFM, "AED", date(2025, 1, 1)),
        (Exchange.QSE, "QAR", date(2024, 3, 3)),
        (Exchange.TADAWUL, "SAR", date(2025, 2, 23)),
    ],
)
def test_loaders_and_registers(
    tmp_path: Path, exchange: Exchange, currency: str, closure: date
) -> None:
    path = tmp_path / "volume.csv"
    path.write_text("date,volume\n2025-02-25,125\n2025-02-24,140\n", encoding="utf-8")
    loader = loader_for(exchange)
    assert loader.exchange == exchange
    assert loader.currency == currency
    series = loader.load(path)
    assert series.tolist() == [140.0, 125.0]
    assert series.index[0] == pd.Timestamp("2025-02-24")
    event = next(record for record in load_register(exchange) if record.date == closure)
    assert event.exchange == exchange
    assert event.kind == (ClosureKind.SURPRISE if exchange == Exchange.PSX else ClosureKind.PLANNED)
    assert event.source_url.startswith("https://")
