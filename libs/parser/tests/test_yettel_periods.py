"""Tests of Invoice / Yettel: the periods of the items."""

from typing import TYPE_CHECKING

import pytest
from made_yettel_amounts import SIGNAL
from yettel import BOTH, PLAIN, edit, list_warnings, vary, with_items, with_one_item

if TYPE_CHECKING:
    from made_yettel_pages import MadeBill


@pytest.mark.parametrize("period", ["02.04. - 02.11.", "02.05. - 02.10.", "01.31. - 02.06.", "02.11. - 02.05."])
@BOTH
def test_period_that_does_not_fit(bill: MadeBill, period: str) -> None:
    """The days of a month are those of the period, which lies in the period of the invoice."""
    assert list_warnings(edit(bill, "02.05. - 02.11.", period)) == ["contradictory_dates"]


def test_period_of_an_item_without_days() -> None:
    assert list_warnings(edit(with_one_item(PLAIN), "02.01. - 02.28.", "02.01. - 03.28.")) == ["contradictory_dates"]


@pytest.mark.parametrize("period", ["12.17. - 12.23.", "12.29. - 01.04.", "01.04. - 01.10."])
def test_period_over_the_end_of_a_year(period: str) -> None:
    """The dates of an item have no year, so it can be either one of the invoice."""
    item = SIGNAL._replace(period=period, quantity="07/31")
    bill = vary(with_items(PLAIN, item), period="2030.12.15. - 2031.01.14.")

    assert not list_warnings(bill)
