"""Tests of what is not certain in the invoices of Invoice / ThriveCart, so that it stays a leftover."""

from dataclasses import replace
from typing import Any

import pytest
from deterministic_parser import SHIPPED_LIBRARY, Complete, parse_pdf
from made_carts import LEFT, MadeCart, MadeRow, make_cart
from thrivecart import PLAIN, break_page, is_left, list_leftovers, vary

COURSE, EVENINGS, LATER = PLAIN.rows
SUBTOTAL, TAX, TOTAL = PLAIN.totals
SELLER = PLAIN.seller
BUYER = PLAIN.buyer
NUMBER = "Invoice 000070001"
LONG_NUMBER = "0" * 45
INDENTED = LEFT + 3
LATER_WITH_NOTE = replace(LATER, notes=("7",))


ROW = MadeRow(names=("Clay",), amount="$99.00")


def with_row(**changes: Any) -> MadeCart:  # noqa: ANN401 -- the fields have different types
    """Makes an invoice with one row."""
    row = replace(ROW, **changes)
    return vary(rows=(row,), totals=(TOTAL,))


def is_complete(cart: MadeCart) -> bool:
    return isinstance(parse_pdf(make_cart(cart), SHIPPED_LIBRARY), Complete)


@pytest.mark.parametrize("stray", ["Paid", "7"])
@pytest.mark.parametrize(
    ("left", "top"),
    [
        (505, 42.8),
        (420, 30.8),
        (LEFT, 160),
        (420, 184.8),
        (505, 214),
        (LEFT + 3, 349),
        (LEFT + 12, 349),
        (505, 349),
        (250, 337),
        (LEFT + 3, 425),
        (505, 540),
        (290, 700),
        (290, 20),
    ],
)
def test_stray_text(left: float, top: float, stray: str) -> None:
    changed = vary(extra=((left, top, stray, 9.6),))

    assert not is_complete(changed)


@pytest.mark.parametrize(
    ("changed", "stray"),
    [
        (vary(number=(NUMBER, "7")), "7"),
        (vary(paid=(*PLAIN.paid, "7")), "7"),
        (vary(support=(*PLAIN.support, "7")), "7"),
        (with_row(names=("Clay", "7")), "7"),
        (with_row(notes=("Paid at once", "7")), "7"),
        (vary(rows=(COURSE, EVENINGS, LATER_WITH_NOTE)), "7"),
    ],
    ids=["number", "payment method", "support", "description", "note", "later payment"],
)
def test_digit_below_a_text(changed: MadeCart, stray: str) -> None:
    assert is_left(stray, changed)


@pytest.mark.parametrize(
    ("name", "label"),
    [
        ("company", "Partner info"),
        ("company", "Billing info"),
        ("billing", "Shipping info"),
        ("billing", "Company info"),
        ("headline", "Balance (USD)"),
        ("headline", "Total (USX)"),
        ("headline", "Total USD"),
        ("number", ("Order 000070001",)),
        ("number", ("Credit note 000070001",)),
        ("paid", ("Refunded via PayPal",)),
        ("support", ("Contact sales: help@maple.example",)),
        ("link", "Click here to pay"),
        ("notice", "Your order was processed by Maple."),
        ("headers", ("Description", "Balance")),
        ("headers", ("Service", "Total")),
    ],
)
def test_label_with_another_meaning(name: str, label: object) -> None:
    assert not is_complete(vary(**{name: label}))


@pytest.mark.parametrize(
    "totals",
    [
        (TAX, SUBTOTAL, TOTAL),
        (("Net:", "$90.00"), TAX, TOTAL),
        (SUBTOTAL, ("VAT (10%):", "$9.00"), TOTAL),
        (SUBTOTAL, ("Discount (10%):", "$9.00"), TOTAL),
        (SUBTOTAL, ("Sales tax:", "$9.00"), TOTAL),
        (SUBTOTAL, TAX, ("Balance:", "$99.00")),
        (SUBTOTAL, TAX, ("Total 7:", "$99.00")),
        (SUBTOTAL, TAX),
        (SUBTOTAL, TOTAL),
        (SUBTOTAL, TAX, ("Late fee:", "$5.00"), TOTAL),
        (SUBTOTAL, TAX, TOTAL, ("Deposit:", "$5.00")),
        (SUBTOTAL, TAX, TOTAL, TOTAL),
        (("Refund:", "$99.00"),),
        (),
    ],
)
def test_totals_that_are_not_certain(totals: tuple[tuple[str, str], ...]) -> None:
    assert not is_complete(vary(totals=totals))


@pytest.mark.parametrize(
    "amount",
    [
        "99.00",
        "$99",
        "$99.0",
        "$99.000",
        "$.50",
        "$-99.00",
        "-$99.00",
        "$ 99.00",
        "No$ 99.00",
        "CA$99.00",
        "$1099.00",
        "$099.00",
        "USD 99.00",
        "99.00 $",
        "$99.00 7",
        "Paid",
    ],
)
def test_amount_that_is_not_certain(amount: str) -> None:
    assert is_left(amount, with_row(amount=amount))
    assert not is_complete(vary(totals=(("Total:", amount),)))
    assert not is_complete(vary(amount=amount))


@pytest.mark.parametrize(
    "number",
    [
        "Paid",
        "7",
        "000070001 Paid",
        "000070001 7",
        "2031-05-03",
        "05/03/2031",
        "000070001-",
        "000070001 Due 7",
        "00007O001",
    ],
)
def test_number_that_is_not_certain(number: str) -> None:
    assert is_left(number, vary(number=(f"Invoice {number}",)))


@pytest.mark.parametrize(
    "parts",
    [
        ("000070001",),
        (LONG_NUMBER, "123 Paid"),
        ("000070001", "123"),
    ],
)
def test_long_number_that_is_not_certain(parts: tuple[str, ...]) -> None:
    number = ("Invoice", *parts)

    assert is_left(parts[-1], vary(number=number))


@pytest.mark.parametrize(
    "date",
    [
        "May 3 2031",
        "May 3th 2031",
        "May 11st 2031",
        "May 32nd 2031",
        "February 30th 2031",
        "Foo 3rd 2031",
        "Due May 3rd 2031",
        "May 3rd 2031 7",
        "5/3/2031",
        "May 3rd 31",
    ],
)
def test_date_that_is_not_certain(date: str) -> None:
    assert date in list_leftovers(vary(date=date))


@pytest.mark.parametrize("method", ["credit card 7", "PayPal: 7", "Invoice", "5/3/2031"])
def test_payment_method_that_is_not_certain(method: str) -> None:
    assert is_left(method, vary(paid=(f"Paid via {method}",)))


@pytest.mark.parametrize("contact", ["Paid", "help@maple.example 7", "help@maple.example Fax: 7", "maple.example", "7"])
def test_contact_that_is_not_certain(contact: str) -> None:
    assert is_left(contact, vary(support=(f"Contact support: {contact}",)))


@pytest.mark.parametrize(
    "line",
    [
        "Company info",
        "Nowhere Billing info",
        "Total: $5.00",
        "Subtotal: 7",
        "Paid via PayPal",
        "Invoice 7",
        "Total (USD)",
        "Kim Contact support: 7",
        "Total $99.00",
        "Total 7",
        "TOTAL",
        "Maple Total $99.00",
        "Maple Total (USD)",
        "Maple Subtotal: 7",
        "Maple Invoice No. 7",
        "Maple Invoice 7",
        "Maple Invoice No. AB-17",
        "Maple Invoice number AB17",
        "Invoice number",
        "Invoice No.",
        "Maple Total,$7.00",
        "Maple Total.$7.00",
        "Maple Subtotal-\N{POUND SIGN}7.00",
        "Maple, paid via card",
        "Subtotal 90",
        "Invoice #7",
        "Description: 7",
        "Sales tax 7",
    ],
)
def test_known_label_in_a_free_text(line: str) -> None:
    seller = (*SELLER, line)
    # The buyer is so short that the line does not move the table.
    buyer = (BUYER[0], line)

    assert is_left(line, vary(seller=seller))
    assert is_left(line, vary(buyer=buyer))


@pytest.mark.parametrize("line", ["Total: 7", "Clay Subtotal: 7", "Billing info", "Sales tax (10%)"])
def test_known_label_in_an_item(line: str) -> None:
    assert is_left(line, with_row(names=(line,)))
    assert is_left(line, with_row(notes=(line,)))


def test_wide_gap_in_a_free_text() -> None:
    line = "Maple      Paid"

    assert not is_complete(vary(seller=(line, *SELLER)))
    assert not is_complete(vary(buyer=(*BUYER, line)))


def test_line_that_is_too_near() -> None:
    crowded = vary(extra=((LEFT, 250, "Stray", 9.6),))

    assert not is_complete(crowded)


@pytest.mark.parametrize(
    "rows",
    [
        (LATER, COURSE),
        (MadeRow(names=("Clay",), amount=""), COURSE),
        (MadeRow(names=("",), amount="$5.00"), COURSE),
    ],
    ids=["later payment without an item", "no amount", "no description"],
)
def test_row_that_is_not_certain(rows: tuple[MadeRow, ...]) -> None:
    assert not is_complete(vary(rows=rows))


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (LEFT, 20),
        (LEFT, 39.2),
        (INDENTED, 52),
        (INDENTED, 66.2),
        (INDENTED, 79),
        (290, 39.2),
        (290, 805),
    ],
)
def test_stray_text_on_the_next_page(left: float, top: float) -> None:
    rows = (COURSE, break_page(EVENINGS), LATER)
    changed = vary(rows=rows, late_extra=((left, top, "Stray", 9.6),))

    assert is_complete(vary(rows=rows))
    assert not is_complete(changed)


@pytest.mark.parametrize(
    "wording", ["Page {count} of {number}", "Page {number} of 9", "Page 9 of {count}", "{number}/{count}", ""]
)
def test_page_numbers_that_are_not_certain(wording: str) -> None:
    rows = (COURSE, break_page(EVENINGS), LATER)

    assert not is_complete(vary(rows=rows, page_number=wording))


def test_line_that_had_space_for_the_next_word() -> None:
    line = "A glaze clay course oven beginner kiln evening colour lesson winter"

    assert is_left("summer", with_row(names=(line, "summer")))
