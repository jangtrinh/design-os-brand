"""The suite can be split over machines without losing a test."""
import pytest

from conftest import share


@pytest.mark.parametrize("of", [1, 2, 4, 7])
def test_the_shares_together_are_the_whole_suite(of):
    items = list(range(23))
    parts = [share(items, f"{n + 1}/{of}") for n in range(of)]
    assert sorted(v for part in parts for v in part) == items


@pytest.mark.parametrize("part", ["0/4", "5/4"])
def test_a_share_that_does_not_exist_is_refused(part):
    with pytest.raises(pytest.UsageError, match="write it as"):
        share([1, 2, 3], part)
