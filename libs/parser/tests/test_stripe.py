"""Tests of the schema Invoice / Stripe with made-up documents; the samples are in `cases`."""

from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from made_stripe import LEFT_ALIGNED, NARROW, PAGE_BREAK, WIDE, Design, MadeReceipt, make_receipt
from stripe import (
    BANK,
    PAYMENTS,
    PLAIN,
    RECEIPT,
    list_leftovers,
    list_warnings,
    read_fields,
    read_incomplete,
    vary,
    with_total,
)

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

FIELDS: Mapping[str, Any] = MappingProxyType(
    {
        "kind": "invoice",
        "invoice_number": "MT-501",
        "issue_date": "2031-05-23",
        "due_date": "2031-06-06",
        "currency": "USD",
        "currency_symbol": "$",
        "custom_fields": [{"name": "Project", "text": "Clay"}],
        "brand": "Maple Test Lessons",
        "seller_name": "Maple Test Lessons",
        "seller": "Maple Test Lessons\n8 Invented Lane\nPlaceholder Town",
        "seller_tax_ids": "QQ VAT QQ000",
        "buyer": "Sam Placeholder\n31 Pretend Road\nNowhere",
        "ship_to": "Back door",
        "memo": "Bring an apron.",
        "items": [
            {
                "description": "Pottery lesson",
                "period": "May 23\N{EN DASH}Jun 23, 2031",
                "period_start": "2031-05-23",
                "period_end": "2031-06-23",
                "quantity": "2",
                "unit_price": "40.00",
                "tax_rate": "0",
                "tax_note_number": 1,
                "amount": "80.00",
            },
            {
                "description": "Clay",
                "quantity": "3",
                "unit_price": "7.10",
                "tax_rate": "0",
                "tax_note_number": 1,
                "amount": "21.30",
            },
        ],
        "subtotal": "101.30",
        "discounts": [
            {"name": "WELCOME", "percent_off": "10", "amount": "-10.13"},
            {"name": "SPRING", "amount_off": "7.80", "amount": "-7.80"},
        ],
        "total_excluding_tax": "83.37",
        "taxes": [{"name": "QQ VAT", "rate": "8", "base": "83.37", "amount": "6.67"}],
        "tax_notes": [{"number": 1, "text": "A pretend sentence about the tax"}],
        "total": "90.04",
        "amount_due": "90.04",
        "notes": "Nothing here is real.",
    }
)
# What a document without an optional part has in its place, and the fields that are empty then.
OPTIONAL_PARTS: Mapping[str, object] = MappingProxyType(
    {
        "brand": (),
        "seller": (),
        "seller_tax_ids": (),
        "delivery": (),
        "link": "",
        "memo": (),
        "notes": (),
        "footer": "",
    }
)
EMPTY_FIELDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "brand": ("brand",),
        "seller": ("seller", "seller_name"),
        "seller_tax_ids": ("seller_tax_ids",),
        "delivery": ("ship_to",),
        "link": (),
        "memo": ("memo",),
        "notes": ("notes",),
        "footer": (),
    }
)
COMBINATIONS = (*combinations(OPTIONAL_PARTS, 2), tuple(OPTIONAL_PARTS))
DESIGNS = (WIDE, NARROW, LEFT_ALIGNED)
CLAY_BELOW_A_HEADER = ((f"{PAGE_BREAK}Clay",), "3", "$7.10", "0%", "$21.30")
NO_TAX_ITEMS = (
    (("Pottery lesson",), "2", "$40.00", "", "$80.00"),
    (("Clay",), "3", "$7.10", "", "$21.30"),
)
NO_TAX_HEADER = ("Description", "Qty", "Unit price", "Amount")
NO_TAX = vary(header=NO_TAX_HEADER, items=NO_TAX_ITEMS, tax_note="", mark="")
RECEIPT_FIELDS: Mapping[str, Any] = MappingProxyType(
    {
        "kind": "receipt",
        "invoice_number": "MT-501",
        "receipt_number": "5005-0001",
        "payment_date": "2031-06-01",
        "payment_method": "Card - 0000",
        "amount_paid": "90.04",
        "subscription_notice": "The lessons go on.\nEnd them at any time.",
        "payments": [
            {"method": "Card - 0000", "payment_date": "2031-06-01", "amount": "90.04", "receipt_number": "5005-0001"}
        ],
    }
)
NO_RECEIPT_NUMBER = vary(RECEIPT, numbers=RECEIPT.numbers[::2], footer="")
# A receipt has other dates, and "$" alone does not say which currency it is.
INVOICE_FIELDS = ("issue_date", "due_date", "amount_due", "custom_fields", "currency", "notes")
BANK_FIELDS: Mapping[str, str] = MappingProxyType(
    {
        "bank_account_holder": "Maple Test Lessons",
        "bank_name": "Pretend Bank",
        "bank_routing_number": "000000501",
        "bank_account_number": "000000000501",
        "bank_swift_code": "TEST0501",
        "bank_reference": "MT-501",
    }
)
WITHOUT_TAX = ("", "Unit price", "", "Amount")
WITHOUT_TAX_HEADER = ("Description", "Qty", "(excl. tax)", "(excl. tax)")


def leave_out(names: Collection[str]) -> dict[str, Any]:
    """Returns the fields of the plain invoice without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


@pytest.mark.parametrize("design", DESIGNS, ids=["wide", "narrow", "left"])
def test_every_design_gives_the_same_data(design: Design) -> None:
    receipt = vary(design=design)

    assert read_fields(receipt) == FIELDS
    assert not list_warnings(receipt)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_combinations_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes = {name: OPTIONAL_PARTS[name] for name in missing}
    # A seller without a name has no numbers for the tax either.
    if "seller" in missing:
        changes["seller_tax_ids"] = ()
        missing = (*missing, "seller_tax_ids")
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(vary(**changes)) == leave_out(empty)


def test_receipt() -> None:
    assert read_fields(RECEIPT) == leave_out(INVOICE_FIELDS) | dict(RECEIPT_FIELDS)
    assert list_warnings(RECEIPT) == ["ambiguous_currency"]


@pytest.mark.parametrize("place", [1, 2])
def test_receipt_with_several_payments(place: int) -> None:
    rows = list(PAYMENTS)
    rows.insert(place, ("Cash", "June 2, 2031", "$1.15", "5005-0002"))
    receipt = vary(RECEIPT, payments=tuple(rows))
    methods = [payment["method"] for payment in read_fields(receipt)["payments"]]

    assert sorted(methods) == ["Card - 0000", "Cash"]
    assert list_warnings(receipt) == ["ambiguous_currency"]


@pytest.mark.parametrize(
    "payment",
    [
        ("Card - 0000", "June 1, 2031", "$90.04", "5005-0002"),
        ("Card - 0000", "June 2, 2031", "$90.04", "5005-0001"),
        ("Card - 0000", "June 1, 2031", "$1.15", "5005-0001"),
    ],
    ids=["number", "date", "amount"],
)
def test_payment_that_contradicts_the_receipt(payment: tuple[str, ...]) -> None:
    receipt = vary(RECEIPT, payments=(PAYMENTS[0], payment))

    assert list_warnings(receipt) == ["ambiguous_currency", "payment_differs"]


def test_lone_text_below_the_payments() -> None:
    payments = (PAYMENTS[0], ("Paid", "", "", ""))
    receipt = vary(NO_RECEIPT_NUMBER, payments=payments)

    assert read_incomplete(receipt).failure is None
    assert list_leftovers(receipt) == ["Paid"]


def test_receipt_without_its_number_agrees_with_any() -> None:
    assert list_warnings(NO_RECEIPT_NUMBER) == ["ambiguous_currency"]


@pytest.mark.parametrize("design", [WIDE, NARROW], ids=["wide", "narrow"])
@pytest.mark.parametrize("notes", [(), PLAIN.notes], ids=["no notes", "notes"])
def test_bank_details(design: Design, notes: tuple[str, ...]) -> None:
    fields = read_fields(vary(BANK, design=design, notes=notes))

    assert {name: fields[name] for name in BANK_FIELDS} == BANK_FIELDS


def test_prices_without_tax() -> None:
    receipt = vary(NO_TAX, upper_header=WITHOUT_TAX, header=WITHOUT_TAX_HEADER, memo=())

    assert read_fields(receipt)["prices_exclude_tax"]


def test_table_without_a_tax_column() -> None:
    fields = read_fields(NO_TAX)

    assert "tax_notes" not in fields
    assert "tax_rate" not in fields["items"][0]


@pytest.mark.parametrize(
    "receipt",
    [
        vary(items=(PLAIN.items[0], CLAY_BELOW_A_HEADER)),
        with_total(0, f"{PAGE_BREAK}Subtotal"),
        vary(tax_note=f"{PAGE_BREAK}{PLAIN.tax_note}"),
    ],
    ids=["item", "totals", "sentence about the tax"],
)
def test_part_that_starts_a_page(receipt: MadeReceipt) -> None:
    assert read_fields(receipt) == FIELDS


@pytest.mark.parametrize("number", range(len(BANK.bank)))
def test_bank_details_that_go_on_at_every_line(number: int) -> None:
    label, printed = BANK.bank[number]
    details = list(BANK.bank)
    details[number] = (f"{PAGE_BREAK}{label}", printed)
    fields = read_fields(vary(BANK, bank=tuple(details)))

    assert {name: fields[name] for name in BANK_FIELDS} == BANK_FIELDS


def test_payments_that_start_a_page() -> None:
    receipt = vary(RECEIPT, payment_heading=f"{PAGE_BREAK}Payment history", tax_note="", mark="")

    assert read_fields(receipt)["payments"] == RECEIPT_FIELDS["payments"]


@pytest.mark.parametrize("missing", ["title", "headline"])
def test_other_layout(missing: str) -> None:
    pdf = make_receipt(vary(**{missing: ""}))

    assert parse_pdf(pdf, SHIPPED_LIBRARY) == UnknownLayout()
