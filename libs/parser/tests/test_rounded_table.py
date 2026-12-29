"""Checks the fields of Invoice / Rounded Table, each with an invoice in which one thing is different."""

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout
from made_rounded_tables import make_rounded_table
from rounded_table import (
    PLAIN,
    is_left,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    vary_detail,
    vary_total,
)

OTHER_HEADERS = (
    ("Discount", "VAT", "Total"),
    ("VAT", "Price", "Total"),
    ("Price", "VAT", "Net"),
)
# Beside the title, in the table, in the totals, below the recipient and in the footer.
PLACES = (
    (300, 85),
    (48, 331.5),
    (364.6, 331.5),
    (377, 318),
    (400.4, 331.5),
    (553, 412),
    (218.3, 220),
    (230, 800),
)


def test_every_part_is_read() -> None:
    answer = read_complete(PLAIN)

    assert not answer.warnings
    assert read_fields(PLAIN) == {
        "invoice_number": "T-7002",
        "issue_date": "2031-06-03",
        "currency": "EUR",
        "total": "1452.00",
        "currency_symbol": "€",
        "kind": "invoice",
        "order_number": "M-7001",
        "order_date": "2031-06-02",
        "payment_method": "gift card",
        "shipping_method": "by bicycle",
        "buyer": "Sam Placeholder\n31 Pretend Road\n00031 Nowhere\nTestland",
        "ship_to": "Kim Placeholder\n8 Invented Lane",
        "items": [
            {
                "description": "Test Lantern",
                "quantity": "2",
                "unit_price": "600.00",
                "tax": "240.00",
                "total": "1440.00",
            },
            {
                "description": "Sending the parcel",
                "quantity": "1",
                "unit_price": "10.00",
                "tax": "2.00",
                "total": "12.00",
            },
        ],
        "total_excluding_tax": "1210.00",
        "tax_rate": "20",
        "tax": "242.00",
        "seller": "Maple Test Pottery\n8 Clay Street\n00008 Placeholder Town",
        "seller_contact": "www.maple.example\nhelp@maple.example",
        "seller_details": "Company no. 00000031\nAccount: EX00 0000 0031",
    }


@pytest.mark.parametrize("count", range(len(PLAIN.details)))
def test_details_can_be_absent(count: int) -> None:
    assert not list_warnings(vary(details=PLAIN.details[:count]))


@pytest.mark.parametrize("name", ["buyer", "ship_to", "contact"])
def test_other_parts_can_be_absent(name: str) -> None:
    assert not list_warnings(vary(**{name: ()}))


@pytest.mark.parametrize(
    ("index", "line"),
    [
        (0, "Order number: M-7001 Phone 23"),
        (0, "ORDER NUMBER: M-7001"),
        (1, "Quote number: T-7002"),
        (1, "Invoice number: Paid"),
        (1, "Invoice number: T-7002 Paid"),
        (1, "Invoice number: T-7002 88"),
        (1, "Invoice number: 3.4.2031"),
        (2, "Due date: June 3 2031"),
        (2, "Invoice date: 03/04/2031"),
        (2, "Invoice date: June 32 2031"),
        (2, "Invoice date: June 3 2031 Paid"),
        (4, "Payment Method: Ship to"),
        (4, "Payment Method: €5.00"),
        (4, "Payment Method: Total"),
        (4, "Payment Method: Tax ID"),
        (4, "Payment Method: gift card Paid"),
        (4, "Payment Method: not paid"),
        (4, "Payment Method: Refunded to gift card"),
        (5, "Shipping method: Cancelled"),
        (5, "Shipping method: by bicycle, order date"),
    ],
)
def test_an_unclear_detail_is_left(index: int, line: str) -> None:
    assert is_left(line, vary_detail(index, line))


def test_swapped_details_are_left() -> None:
    first, *_, last = PLAIN.details

    assert is_left(last, vary(details=(last, first)))


def test_a_harmless_header_can_have_another_wording() -> None:
    headers = ("Article", "Pcs", *PLAIN.headers[2:])

    assert list_warnings(vary(headers=headers)) == ["unknown_label", "unknown_label"]


@pytest.mark.parametrize("headers", OTHER_HEADERS)
def test_the_headers_of_the_amounts_must_be_known(headers: tuple[str, ...]) -> None:
    pdf = make_rounded_table(vary(headers=("Product", "Qty", *headers)))

    parse_as(UnknownLayout, pdf, SHIPPED_LIBRARY)


@pytest.mark.parametrize(
    ("index", "label"),
    [
        (0, "Subtotal"),
        (0, "Total incl. VAT"),
        (1, "Discount 20%"),
        (1, "VAT 20% 7"),
        (2, "Total"),
        (2, "Deposit"),
    ],
)
def test_the_labels_of_the_totals_must_be_known(index: int, label: str) -> None:
    _, amount = PLAIN.totals[index]

    assert is_left(amount, vary_total(index, label, amount))


def test_another_row_in_the_totals_is_left() -> None:
    fee = ("Late fee", "€5.00")
    first, *others = PLAIN.totals
    between = vary(totals=(first, fee, *others))
    below = vary(totals=(first, *others, fee))

    assert is_left("Late fee", between)
    assert is_left("Late fee", below)


@pytest.mark.parametrize("text", ["Paid", "7"])
@pytest.mark.parametrize(("left", "top"), PLACES)
def test_a_stray_text_is_left(left: float, top: float, text: str) -> None:
    extra = (left, top, text, 9.375)

    assert list_leftovers(vary(extra=(extra,)))


@pytest.mark.parametrize(
    "lines",
    [
        ("Payment Method: bank transfer on arrival not", "paid"),
        ("Payment Method: cash transfer on arrival Tax", "ID"),
    ],
)
def test_a_doubtful_wording_on_two_lines_is_left(lines: tuple[str, ...]) -> None:
    assert is_left(lines[1], vary(details=lines))


def test_a_long_wording_can_have_two_lines() -> None:
    lines = ("Payment Method: bank transfer on receipt of", "parcels")

    assert read_fields(vary(details=lines))["payment_method"] == "bank transfer on receipt of\nparcels"
