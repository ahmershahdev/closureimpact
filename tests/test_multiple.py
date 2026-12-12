import pytest

from closureimpact.checks.multiple import holm_adjust


def test_holm_keeps_case_labels_and_caps_large_values() -> None:
    assert holm_adjust({"b": 0.03, "a": 0.01, "c": 0.02, "d": 0.9}) == pytest.approx(
        {"a": 0.04, "b": 0.06, "c": 0.06, "d": 0.9}
    )
    assert holm_adjust({"a": 0.9, "b": 0.9}) == {"a": 1.0, "b": 1.0}
    assert not holm_adjust({})


@pytest.mark.parametrize("bad", [-1, 1.1, float("nan")])
def test_holm_validates_the_whole_family(bad: float) -> None:
    with pytest.raises(ValueError, match="P-values"):
        holm_adjust({"good": 0.05, "bad": bad})
