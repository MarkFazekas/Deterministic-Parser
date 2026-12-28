"""Tests of made-up invoices like Invoice / Wise Web whose texts are too long, too close or in the wrong place."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from wise_web import PLAIN, list_leftovers

if TYPE_CHECKING:
    from collections.abc import Sequence

    from made_invoices import MadeInvoice

LONG_LINE = "accounts.payable.of.the.buyer@northfield.example"
LONG_TEXT = "The buyer pays the invoice of this order"
LONG_TERMS = "The buyer pays the invoice of this order soon, or later sums bear interest from that day"
SWAPPED_TERMS = ("TERMS", "Pay soon.")
LONG_NUMBER = "INV-2026-000000000000-ABCD"
NUMBER, ISSUED, DUE, BUYER, SELLER, ORDER = PLAIN.labels  # noqa: WPS236 -- the grid has six labels


@pytest.mark.parametrize(
    ("left", "baseline"),
    [(54, 168.5), (179, 168.5), (54, 260), (54, 349)],
    ids=["buyer", "seller", "description", "terms"],
)
def test_lines_that_are_too_close_are_leftovers(left: float, baseline: float) -> None:
    extra = (left, baseline, "Between the lines", 10)

    assert "Between the lines" in list_leftovers(replace(PLAIN, extra=(extra,)))


@pytest.mark.parametrize(
    ("changed", "text"),
    [
        (replace(PLAIN, buyer=("Sample", LONG_LINE)), LONG_LINE),
        (replace(PLAIN, buyer=("Sample", LONG_TEXT)), LONG_TEXT),
        (replace(PLAIN, seller=("Sample", LONG_LINE)), LONG_LINE),
        (replace(PLAIN, top_texts=(LONG_NUMBER, "", "")), LONG_NUMBER),
        (replace(PLAIN, terms=("TERMS", "First", "Second", LONG_TERMS)), LONG_TERMS),
    ],
    ids=["buyer", "buyer with spaces", "seller", "number", "terms"],
)
def test_text_that_crosses_a_column_is_not_cut(changed: MadeInvoice, text: str) -> None:
    assert list_leftovers(changed) == [text]


@pytest.mark.parametrize(
    ("changed", "expected"),
    [
        (
            replace(PLAIN, labels=(NUMBER, DUE, ISSUED, BUYER, SELLER, ORDER)),
            [DUE, ISSUED, "27/12/2026", "11/01/2027"],
        ),
        (
            replace(PLAIN, labels=(NUMBER, ISSUED, DUE, SELLER, BUYER, ORDER)),
            [SELLER, BUYER, *PLAIN.buyer, *PLAIN.seller],
        ),
        (replace(PLAIN, header=("Description", "QTY", "Unit cost", "Amount")), ["QTY", "Unit cost"]),
        (replace(PLAIN, terms=PLAIN.bank, bank=SWAPPED_TERMS), PLAIN.bank + SWAPPED_TERMS),
    ],
    ids=["dates", "parties", "columns", "blocks"],
)
def test_labels_in_the_wrong_place_are_leftovers(changed: MadeInvoice, expected: Sequence[str]) -> None:
    leftovers = list_leftovers(changed)

    assert set(expected) <= set(leftovers)


def test_seller_that_runs_into_the_table_is_a_leftover() -> None:
    extra = (179, 254, "Second warehouse", 10)

    assert list_leftovers(replace(PLAIN, extra=(extra,))) == ["Second warehouse"]
