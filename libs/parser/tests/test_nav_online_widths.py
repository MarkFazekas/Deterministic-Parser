"""Tests of the items of Invoice / Nav Online whose texts nearly touch, and of a VAT with another rounding."""

from typing import TYPE_CHECKING

import pytest
from made_online_invoices import MadeItem
from nav_online import BOTH, PLAIN, join_leftovers, list_warnings, read_fields, vary_from, with_totals

if TYPE_CHECKING:
    from made_online_invoices import Lines, MadeInvoice

JUG, VASE = PLAIN.items
# It ends 6 points before the quantity.
LONG_NAME = "Clay jug " + 16 * "n"
ENDS = ("", "l", "t", "r", "ll", "tl", "n", "rt")
# Its VAT is that of the exact product, which is a cent more than that of the rounded net amount.
LESSON = ("8,68", "hours", "8 914,80", "27%", "20 892,73", "77 380,46", "98 273,19")


def with_name(invoice: MadeInvoice, name: str) -> MadeInvoice:
    return vary_from(invoice, items=(JUG._replace(names=(name,)), VASE))


def with_item(invoice: MadeInvoice, cells: Lines) -> MadeInvoice:
    """Makes an invoice with one item, whose amounts are also those of the summary."""
    rate, *amounts = cells[3:]
    vat, net, gross = (f"{amount} HUF" for amount in amounts)
    item = MadeItem(("Jug",), cells)
    changed = vary_from(invoice, items=(item,), groups=((rate, vat),))
    return with_totals(changed, net, vat, gross, gross)


def read_item(invoice: MadeInvoice) -> dict[str, str]:
    """Returns the fields of the first item."""
    fields: dict[str, str] = read_fields(invoice)["items"][0]
    return fields


def write(number: int) -> str:
    """Writes a number as the layout does, such as "7 090,00"."""
    return f"{number:_},00".replace("_", " ")


@BOTH
@pytest.mark.parametrize("sign", ["", "-"])
@pytest.mark.parametrize("digits", range(1, 9))
def test_amounts_of_any_length(invoice: MadeInvoice, sign: str, digits: int) -> None:
    """The amounts of a large item nearly touch."""
    net = int("6" * (digits - 1) + "5")
    vat = net // 5
    written = [write(number) for number in (vat, net, net + vat)]
    amounts = [sign + amount for amount in written]
    cells = (f"{sign}1,00", "pcs", written[1], "20%", *amounts)
    item = read_item(with_item(invoice, cells))

    assert item["net"] == f"{sign}{net}.00"
    assert item["gross"] == f"{sign}{net + vat}.00"


@BOTH
@pytest.mark.parametrize("end", ENDS)
def test_name_that_nearly_touches_the_quantity(invoice: MadeInvoice, end: str) -> None:
    """The gap gets narrower from 6 to 0.6 points."""
    item = read_item(with_name(invoice, LONG_NAME + end))

    assert item["name"] == LONG_NAME + end
    assert item["quantity"] == "3.00"


@BOTH
def test_name_with_a_digit_near_the_quantity(invoice: MadeInvoice) -> None:
    """Nobody can tell whether the digit is a part of the quantity."""
    name = LONG_NAME.removesuffix("n") + "l 5"

    assert "Clay jug" in join_leftovers(with_name(invoice, name))


def test_amounts_without_a_gap_are_a_leftover() -> None:
    cells = ("1,00", "pcs", "5,00", "20%", "1,00", "5,00 6,00", "7,00")

    assert "5,00 6,00" in join_leftovers(with_item(PLAIN, cells))


@BOTH
def test_vat_that_was_rounded_from_the_exact_product(invoice: MadeInvoice) -> None:
    changed = with_item(invoice, LESSON)

    assert read_fields(changed)["vat_total"] == "20892.73"
    assert "amounts_do_not_add_up" not in list_warnings(changed)
