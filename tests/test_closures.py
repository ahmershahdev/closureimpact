from datetime import date
from io import StringIO

import pytest

from closureimpact.closures import ClosureKind, Exchange, load_register, read_closures

HEADER = "exchange,date,announced_on,reason,kind,source_url\n"
ROW = "PSX,2022-11-09,2022-11-08,Iqbal Day,surprise,https://example.org/notice\n"


def test_reviewed_psx_register() -> None:
    planned, surprise, *_ = load_register(Exchange.PSX)
    assert planned.kind == ClosureKind.PLANNED
    assert planned.notice_days == 62
    assert surprise.date == date(2022, 11, 9)
    assert surprise.notice_days == 1
    assert surprise.source_url.endswith("197606-1.pdf")


@pytest.mark.parametrize(
    ("contents", "error"),
    [
        ("date\n", "columns"),
        (HEADER + ROW + ROW, "Multiple"),
        (HEADER + ROW.replace("2022-11-08", "2022-11-10"), "after"),
        (HEADER + ROW.replace("https://", "http://"), "HTTPS"),
        (HEADER + ROW.replace("Iqbal Day", ""), "reason"),
    ],
)
def test_invalid_register(contents: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        read_closures(StringIO(contents))
