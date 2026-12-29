"""Tests of the schema Invoice / LinkedIn with made-up invoices; the samples are in `cases`."""

from itertools import compress, product
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from linkedin import PLAIN, list_warnings, read_fields, read_notes, vary, vary_cell, vary_item, vary_text
from made_linkedin import EMPTY, wrap_code

if TYPE_CHECKING:
    from collections.abc import Mapping

FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "invoice_number": "88000771",
        "currency": "EUR",
        "total": "144.00",
        "effective_date": "2031-05-04",
        "transaction_id": "T00771",
        "transaction_date": "2031-05-16",
        "buyer_email": "sam@maple.example",
        "amount": "144.00",
        "billing_frequency": "Weekly",
        "payment_method": "CARD ****0000",
        "buyer": "Sam Placeholder\n00700, Nowhere",
        "buyer_vat_number": "ZZ00700",
        "buyer_details": "Placeholder Bakery\n8 Invented Lane\n00700 Nowhere",
        "seller_name": "Maple Test Ltd.",
        "seller_address": "5 Invented Square, Nowhere",
        "seller_vat_number": "ZZ00500",
        "items": [
            {
                "name": "Bakery Workshop",
                "details": "May 4 to June 3, 2031",
                "rate": "70.25",
                "quantity": "2",
                "price": "140.50",
            },
            {"name": "Apron", "rate": "9.50", "quantity": "1", "price": "9.50"},
        ],
        "discount_name": "Rebate for early bakers",
        "discount": "-30.00",
        "subtotal": "120.00",
        "tax_rate": "20",
        "tax": "24.00",
        "amount_paid": "144.00",
        "balance": "0.00",
    }
)
NOTES = (
    "The plan renews every week, and we charge the same card\nuntil somebody ends it.",
    "A cake is a part of it.",
    "Write to help@maple.example with any question.",
)
# What can be missing at the top.
PARTS: tuple[Mapping[str, object], ...] = (
    {"first_row": (EMPTY,) * 4},
    {"buyer": None},
    {"tax_id": EMPTY},
    {"box": ()},
    {"title": ("Tax Invoice",), "address": (), "vat": ()},
    {"notes": ()},
)
# The fields that are empty without that part.
EMPTY_FIELDS = (
    ("effective_date", "transaction_id", "invoice_number", "buyer_email"),
    ("buyer",),
    ("buyer_vat_number",),
    ("buyer_details",),
    ("seller_name", "seller_address", "seller_vat_number"),
    (),
)
CHOICES = tuple(product((True, False), repeat=len(PARTS)))
LONG_CODE = "7Q" * 30


def without(*names: str) -> dict[str, object]:
    """Returns the fields of the plain invoice without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert read_notes(PLAIN) == list(NOTES)
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", CHOICES)
def test_missing_parts(missing: tuple[bool, ...]) -> None:
    changes: dict[str, object] = {}
    for part in compress(PARTS, missing):
        changes.update(part)
    empty = [name for names in compress(EMPTY_FIELDS, missing) for name in names]

    assert read_fields(vary(**changes)) == without(*empty)


@pytest.mark.parametrize(
    ("row", "place", "name"),
    [
        ("first_row", 0, "effective_date"),
        ("first_row", 1, "transaction_id"),
        ("first_row", 2, "invoice_number"),
        ("first_row", 3, "buyer_email"),
        ("second_row", 1, "transaction_date"),
        ("second_row", 2, "billing_frequency"),
        ("second_row", 3, "payment_method"),
    ],
)
def test_missing_value(row: str, place: int, name: str) -> None:
    assert read_fields(vary_cell(row, place, EMPTY)) == without(name)


def test_seller_without_vat_number() -> None:
    assert "seller_vat_number" not in read_fields(vary(vat=()))


def test_no_items() -> None:
    amount = "EUR0.00"
    totals = tuple((label, amount) for label, _ in PLAIN.totals)
    second_row = (("Amount", (amount,)), *PLAIN.second_row[1:])
    changed = vary(items=(), totals=totals, second_row=second_row)

    assert not read_fields(changed).get("items")
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    ("row", "place", "name", "code"),
    [
        ("first_row", 1, "transaction_id", LONG_CODE),
        ("first_row", 2, "invoice_number", LONG_CODE),
        ("first_row", 3, "buyer_email", f"{LONG_CODE}@maple.example"),
    ],
)
def test_code_that_is_broken_inside_a_word(row: str, place: int, name: str, code: str) -> None:
    label, _ = getattr(PLAIN, row)[place]
    changed = vary_cell(row, place, (label, wrap_code(code)))

    assert read_fields(changed)[name] == code


def test_thousands() -> None:
    changed = vary_item(0, rate="EUR0.10", quantity="1,405")

    assert read_fields(changed)["items"][0]["quantity"] == "1405"
    assert not list_warnings(changed)


@pytest.mark.parametrize("count", range(1, 10))
def test_box_with_any_number_of_lines(count: int) -> None:
    box = tuple(f"Bakery part {number}" for number in range(count))

    fields = read_fields(vary(box=box))

    assert fields["buyer_details"] == "\n".join(box)


@pytest.mark.parametrize("frequency", ["Weekly", "Half-yearly", "Ratebound"])
def test_frequencies(frequency: str) -> None:
    assert read_fields(vary_text("second_row", 2, frequency))["billing_frequency"] == frequency


@pytest.mark.parametrize("code", ["T0077177177177177177", "T00771771771771771771"])
def test_code_that_nearly_fills_its_column(code: str) -> None:
    assert read_fields(vary_text("first_row", 1, code))["transaction_id"] == code


@pytest.mark.parametrize("email", ["sam@maple.example", "sam@maple.xn--7a", "s.p+7@a.maple.example"])
def test_email_addresses(email: str) -> None:
    assert read_fields(vary_text("first_row", 3, email))["buyer_email"] == email


@pytest.mark.parametrize("method", ["PayPal", "VISA ****0000", "Maple Card ****0000"])
def test_payment_methods(method: str) -> None:
    assert read_fields(vary_text("second_row", 3, method))["payment_method"] == method


def test_label_in_free_text_that_is_not_known() -> None:
    changed = vary(box=(*PLAIN.box, "Fax: 7"))

    assert read_fields(changed)["buyer_details"].endswith("\nFax: 7")
    assert list_warnings(changed) == ["labelled_line_in_text"]
