"""Tests how the schema Invoice / Terms and Notes reads receipts with several pages."""

from typing import TYPE_CHECKING

import pytest
from made_terms_receipts import PAGE_BREAK
from terms_and_notes import OLD, PLAIN, list_leftovers, read_fields, vary

if TYPE_CHECKING:
    from made_terms_receipts import MadeReceipt

POTTERY, CLAY = PLAIN.items
# It fills a page down to the last line that fits.
LONG_NAME = tuple(f"Lesson {number}" for number in range(50))


@pytest.mark.parametrize("place", range(4))
def test_page_break_in_the_totals(place: int) -> None:
    rows = [*PLAIN.rows, PLAIN.last]
    label, amount = rows[place]
    rows[place] = (f"{PAGE_BREAK}{label}", amount)
    *others, last = rows
    changed = vary(rows=tuple(others), last=last)

    assert read_fields(changed) == read_fields(PLAIN)


@pytest.mark.parametrize("plain", [PLAIN, OLD], ids=["new", "old"])
def test_page_break_before_an_item_and_the_terms(plain: MadeReceipt) -> None:
    clay = ((f"{PAGE_BREAK}Clay",), "$7.50", "1", "$7.50")
    terms = (f"{PAGE_BREAK}Terms & Notes", *plain.terms[1:])

    fields = read_fields(vary(plain, items=(POTTERY, clay), terms=terms))

    assert fields == read_fields(plain)


def test_name_that_is_longer_than_a_page() -> None:
    first, *others = LONG_NAME
    name = (f"{PAGE_BREAK}{first}", *others, f"{PAGE_BREAK}The end")
    items = (POTTERY, (name, "$7.50", "1", "$7.50"), CLAY)
    amount = "$105.00"
    rows = (("Subtotal", amount),)
    changed = vary(items=items, rows=rows, last=("Amount Paid (USD)", amount))

    names = [item["name"] for item in read_fields(changed)["items"]]

    assert names[1] == "\n".join((*LONG_NAME, "The end"))


def make_terms(count: int) -> MadeReceipt:
    """Makes a receipt whose terms have some lines on the first page and one on the second."""
    rules = [f"Rule {number}" for number in range(count)]
    return vary(terms=("Terms & Notes", *rules, f"{PAGE_BREAK}Late text"))


def test_terms_go_on_after_a_full_page() -> None:
    fields = read_fields(make_terms(15))

    assert fields["terms"].endswith("Rule 14\nLate text")


def test_terms_do_not_go_on_if_there_was_room() -> None:
    assert list_leftovers(make_terms(10)) == ["Late text"]
