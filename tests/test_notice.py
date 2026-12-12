from dataclasses import replace
from datetime import timedelta

import pytest

from closureimpact.closures import ClosureKind, Exchange, load_register
from closureimpact.closures.notice import NoticeBand, notice_band, summarize_notice_groups


def test_notice_splits_are_based_on_calendar_days_and_keep_kind() -> None:
    planned, surprise, *_ = load_register(Exchange.PSX)
    same_day = replace(surprise, announced_on=surprise.date)
    two_days = replace(surprise, announced_on=surprise.date - timedelta(days=2))
    three_days = replace(planned, announced_on=planned.date - timedelta(days=3))
    planned_short = replace(planned, announced_on=planned.date - timedelta(days=2))
    assert notice_band(same_day) == NoticeBand.SAME_DAY
    assert notice_band(two_days) == NoticeBand.ONE_OR_TWO_DAYS
    assert notice_band(three_days) == NoticeBand.AT_LEAST_THREE_DAYS

    results = summarize_notice_groups({planned_short: 0.1, surprise: 0.2, two_days: 0.4})
    assert len(results) == 2
    assert results[0].kind == ClosureKind.PLANNED
    assert results[0].closures == 1
    assert results[1].kind == ClosureKind.SURPRISE
    assert results[1].closures == 2
    assert results[1].mean_log_effect == pytest.approx(0.3)
    assert summarize_notice_groups({}) == ()

    with pytest.raises(ValueError, match="finite"):
        summarize_notice_groups({planned: float("nan")})
