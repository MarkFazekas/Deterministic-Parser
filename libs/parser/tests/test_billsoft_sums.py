"""Tests of Invoice / Billsoft: amounts that agree, differ by a rounding, or contradict each other."""

from typing import TYPE_CHECKING

import pytest
from billsoft import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    list_leftovers,
    list_warnings,
    read_fields,
    read_incomplete,
    vary,
    with_cells,
    with_groups,
    with_one_item,
)
from deterministic_parser.schemas.sums import MISTAKE, ROUNDING

if TYPE_CHECKING:
    from made_billsoft import MadeInvoice


@pytest.mark.parametrize(
    ("changed", "count"),
    [
        (with_cells(PLAIN, {0: "4.00 pcs"}), 1),
        (with_cells(PLAIN, {1: "11 %"}), 1),
        (with_cells(PLAIN, {2: "1 251.00"}), 1),
        (with_cells(PLAIN, {3: "3 395"}), 3),
        (with_cells(PLAIN, {5: "695"}), 3),
        (with_cells(PLAIN, {6: "4 070 Ft"}), 1),
        (with_groups(PLAIN, {2: "695"}), 3),
        (with_groups(PLAIN, {3: "4 070 Ft"}), 2),
        (vary(total=("Total", "4 225", "675", "4 880 Ft")), 1),
        (vary(payable="Total amount payable: 4 881 Ft"), 1),
    ],
)
def test_contradictions(changed: MadeInvoice, count: int) -> None:
    found = list_warnings(changed)

    assert len(found) == count
    assert set(found) == {MISTAKE}


@pytest.mark.parametrize("quantity", ["100", "1 000"])
def test_no_allowance_grows_with_the_quantity(quantity: str) -> None:
    """A net amount that is wrong by a few units is a mistake, however many pieces there are."""
    net = f"{quantity.replace(' ', '')}3"
    amount = f"{int(net):,}".replace(",", " ")
    changed = with_one_item(PLAIN, f"{quantity}.00 pcs|0 %|10.00|{amount}|0 %|0|{amount} Ft")

    assert list_warnings(changed) == [MISTAKE]


@pytest.mark.parametrize("place", [0, 2, 3, 5])
def test_contradiction_with_unknown_labels(place: int) -> None:
    """There the sums tell which column is which."""
    (_, printed, _), _ = FOREIGN.items
    cell = printed[place].replace("5", "8").replace("3.", "4.")
    changed = with_cells(FOREIGN, {place: cell})

    assert read_incomplete(changed).leftovers


def test_other_order_of_columns_with_unknown_labels() -> None:
    """The VAT and the net amount have changed places."""
    first, last = FOREIGN.items
    items = (
        first._replace(cells=change(first.cells, {3: "675", 5: "3 375"})),
        last._replace(cells=change(last.cells, {3: "0", 5: "830"})),
    )

    assert "3 375" in list_leftovers(vary(FOREIGN, items=items))


@BOTH
def test_product_of_zero_proves_nothing(invoice: MadeInvoice) -> None:
    changed = with_one_item(invoice, "0.00 pcs|0 %|830.00|0|20 %|0|0 Ft")
    if invoice is PLAIN:
        assert read_fields(changed)["total"] == "0"
    else:
        assert read_incomplete(changed).leftovers


@pytest.mark.parametrize(
    "cells",
    [
        # The VAT comes from the rounded net amount, 12.5 -> 13 -> 2.6, and from the exact one, 2.5.
        "1.00 pcs|0 %|12.50|13|20 %|3|16 Ft",
        "1.00 pcs|0 %|62.49|62|20 %|12|74 Ft",
        "1.00 pcs|0 %|62.51|63|20 %|13|76 Ft",
    ],
)
@BOTH
def test_vat_is_rounded_either_way(invoice: MadeInvoice, cells: str) -> None:
    assert not list_warnings(with_one_item(invoice, cells))


@BOTH
def test_vat_one_unit_off(invoice: MadeInvoice) -> None:
    changed = with_one_item(invoice, "1.00 pcs|0 %|100.00|100|20 %|21|121 Ft")

    assert set(list_warnings(changed)) == {ROUNDING}
