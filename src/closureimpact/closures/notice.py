from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from math import fsum, isfinite

from . import Closure, ClosureKind


class NoticeBand(StrEnum):
    SAME_DAY = "same day"
    ONE_OR_TWO_DAYS = "1–2 days"
    AT_LEAST_THREE_DAYS = "3+ days"


def notice_band(closure: Closure) -> NoticeBand:
    if closure.notice_days == 0:
        return NoticeBand.SAME_DAY
    if closure.notice_days <= 2:
        return NoticeBand.ONE_OR_TWO_DAYS
    return NoticeBand.AT_LEAST_THREE_DAYS


@dataclass(frozen=True, slots=True)
class NoticeSummary:
    kind: ClosureKind
    notice: NoticeBand
    closures: int
    mean_log_effect: float


def summarize_notice_groups(effects: Mapping[Closure, float]) -> tuple[NoticeSummary, ...]:
    groups: defaultdict[tuple[ClosureKind, NoticeBand], list[float]] = defaultdict(list)
    for closure, effect in effects.items():
        if not isfinite(effect):
            raise ValueError("Closure effects must be finite")
        groups[closure.kind, notice_band(closure)].append(effect)
    return tuple(
        NoticeSummary(kind, band, len(values), fsum(values) / len(values))
        for (kind, band), values in sorted(groups.items())
    )
