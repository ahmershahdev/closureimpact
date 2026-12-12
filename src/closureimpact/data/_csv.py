from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import numpy as np
import pandas as pd

from closureimpact.closures import Exchange


class CSVVolumeLoader:
    exchange: Exchange
    currency: str

    def load(self, path: Path | BinaryIO) -> pd.Series[float]:
        table = pd.read_csv(path, dtype=str)
        if list(table.columns) != ["date", "volume"] or table.empty:
            raise ValueError("Supply nonempty CSV with date,volume columns")
        if not table["date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}", na=False).all():
            raise ValueError("Use YYYY-MM-DD local trading dates")
        index = pd.DatetimeIndex(pd.to_datetime(table["date"], format="%Y-%m-%d"), name="date")
        if not index.is_unique:
            raise ValueError("Duplicate trading date")
        volume = pd.to_numeric(table["volume"], errors="raise").to_numpy(dtype=np.float64)
        if not np.isfinite(volume).all() or np.any(volume < 0):
            raise ValueError("Supply finite, nonnegative volumes")
        return pd.Series(volume, index=index, name="volume").sort_index()
