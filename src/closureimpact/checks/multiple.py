from collections.abc import Hashable, Mapping
from math import isfinite

from statsmodels.stats.multitest import multipletests


def holm_adjust[Key: Hashable](p_values: Mapping[Key, float]) -> dict[Key, float]:
    if not p_values:
        return {}
    keys = list(p_values)
    raw = [p_values[key] for key in keys]
    if any(not isfinite(value) or value < 0 or value > 1 for value in raw):
        raise ValueError("P-values must be finite and between zero and one")
    adjusted = multipletests(raw, method="holm")[1]
    return dict(zip(keys, map(float, adjusted), strict=True))
