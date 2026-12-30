"""Tests of Invoice / Billsoft: numbers, currencies and stamps in unusual forms."""

import pytest
from billsoft import (
    BOTH,
    PLAIN,
    change,
    find_messages,
    list_warnings,
    pick,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
    with_cells,
    with_groups,
    with_one_item,
)
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, parse_pdf
from deterministic_parser.schemas.sums import MISTAKE
from made_billsoft import MadeInvoice, make_invoice


@pytest.mark.parametrize("cell", ["3", "3.0 pcs", "3,00 pcs", "03.00 pcs", "-0.00 pcs", "1000.00 pcs"])
@BOTH
def test_unusual_quantity(invoice: MadeInvoice, cell: str) -> None:
    assert read_incomplete(with_cells(invoice, {0: cell})).leftovers


@pytest.mark.parametrize("cell", ["3 375.00", "3375", "3 37 5", "3.375", "3 375 Ft", "- 3 375"])
@BOTH
def test_unusual_amount(invoice: MadeInvoice, cell: str) -> None:
    assert read_incomplete(with_cells(invoice, {3: cell})).leftovers


@BOTH
def test_two_currencies(invoice: MadeInvoice) -> None:
    assert read_incomplete(with_groups(invoice, {3: "4 050 EUR"})).leftovers


@pytest.mark.parametrize("sign", ["", "-"])
@pytest.mark.parametrize("digits", range(1, 9))
@BOTH
def test_growing_amounts(invoice: MadeInvoice, digits: int, sign: str) -> None:
    """The columns come closer to each other with each digit."""
    net = "87654321"[:digits]
    amount = f"{int(net):,}".replace(",", " ")
    signed = f"{sign}{amount}"
    cells = f"{sign}1.00 pcs|0 %|{amount}.00|{signed}|0 %|0|{signed} Ft"
    changed = with_one_item(invoice, cells)
    fields = read_fields(changed)

    assert fields["items"][0]["net"] == f"{sign}{net}"
    # An invoice is no refund, so a title that says so and a negative total do not fit.
    is_contradiction = sign == "-" and invoice is PLAIN
    assert ("contradictory_kind" in list_warnings(changed)) == is_contradiction
    assert MISTAKE not in list_warnings(changed)


@BOTH
def test_euro(invoice: MadeInvoice) -> None:
    fields = read_fields(with_one_item(invoice, "2.00 pcs|0 %|17.35|34.70|5.5 %|1.91|36.61 EUR"))

    assert pick(fields, "currency", "total") == ["EUR", "36.61"]
    assert fields["items"][0]["vat_rate"] == "5.5"


@pytest.mark.parametrize("stamp", ["CANCELLED", "VOID", "UNPAID"])
@BOTH
def test_stamps(invoice: MadeInvoice, stamp: str) -> None:
    """Whatever line it stands on, it comes back with a warning."""
    first, last = invoice.items
    for changed in (
        vary(invoice, copy_note=stamp),
        vary(invoice, closing=stamp),
        vary(invoice, program=stamp),
        vary(invoice, program_note=stamp),
        vary(invoice, items=(first, last._replace(notes=(stamp,)))),
        vary(invoice, items=(first, last._replace(notes=("It has a dent.", stamp)))),
    ):
        assert stamp in find_messages(read_complete(changed), "unknown_message")


@pytest.mark.parametrize("number", ["00000081-0-007", "x00000081-0-00", "EX 123 4567 89", "00000081-0-00 Paid", "81"])
def test_unusual_tax_number(number: str) -> None:
    details = change(PLAIN.seller_details, {0: f"Tax number: {number}"})
    answer = parse_pdf(make_invoice(vary(seller_details=details)), SHIPPED_LIBRARY)

    assert number in find_messages(answer, "unusual_number")
    # It is read into its own field, or it is a leftover, but it is no part of the address.
    if isinstance(answer, Complete):
        fields = answer.data.model_dump()
        assert pick(fields, "seller_tax_number", "seller_address") == [number, *PLAIN.seller_address]
    else:
        assert isinstance(answer, Incomplete)
        assert any(number in leftover.text for leftover in answer.leftovers)


def test_price_of_zero_proves_no_quantity() -> None:
    clear, unclear, other = (
        with_one_item(PLAIN, f"{quantity} pcs|0 %|0.00|0|20 %|0|0 Ft") for quantity in ("1.00", "1.000", "1,000")
    )

    assert not list_warnings(clear)
    assert list_warnings(unclear) == ["ambiguous_number"]
    assert read_incomplete(other).leftovers


def test_whole_discount_proves_no_quantity() -> None:
    changed = with_one_item(PLAIN, "1.000 pcs|100 %|830.00|0|20 %|0|0 Ft")
    answer = read_complete(changed)

    assert ["amount of the item is zero" in warning.message for warning in answer.warnings] == [True]
