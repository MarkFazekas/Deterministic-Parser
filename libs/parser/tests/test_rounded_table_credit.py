"""Checks that a credit invoice with the layout Rounded Table is never taken for an invoice."""

from dataclasses import replace

import pytest
from made_rounded_tables import MadeItem
from rounded_table import PLAIN, is_left, list_warnings, read_fields, vary

CREDIT_REFERENCE = "Credit invoice for: T-6990"


def negate(amount: str) -> str:
    return amount.replace("€", "€-")


CREDIT = vary(
    title="Credit invoice",
    details=(*PLAIN.details, CREDIT_REFERENCE),
    items=(MadeItem(price="€-10.00", tax="€-2.00", total="€-12.00"),),
    totals=(("Total excl. VAT", "€-10.00"), ("VAT 20%", "€-2.00"), ("Total incl. VAT", "€-12.00")),
)


def test_a_credit_invoice_keeps_its_signs() -> None:
    fields = read_fields(CREDIT)

    assert not list_warnings(CREDIT)
    assert fields["kind"] == "credit note"
    assert fields["original_invoice_number"] == "T-6990"
    assert fields["total"] == "-12.00"
    assert fields["items"][0]["unit_price"] == "-10.00"


def test_a_missing_corrected_invoice_is_reported() -> None:
    invoice = vary(title="Credit invoice", items=CREDIT.items, totals=CREDIT.totals)

    assert list_warnings(invoice) == ["original_invoice_missing"]


def test_a_reference_to_itself_is_reported() -> None:
    details = (*PLAIN.details, "Credit invoice for: T-7002")

    assert list_warnings(replace(CREDIT, details=details)) == ["original_invoice_doubtful"]


def test_an_unusual_sign_is_reported() -> None:
    negative = vary(items=CREDIT.items, totals=CREDIT.totals)
    positive = vary(title="Credit invoice", details=CREDIT.details)

    assert list_warnings(negative) == ["unusual_sign"]
    assert list_warnings(positive) == ["unusual_sign"]


def test_an_invoice_has_no_corrected_invoice() -> None:
    assert is_left(CREDIT_REFERENCE, vary(details=CREDIT.details))


@pytest.mark.parametrize("title", ["Credit note", "Refunded invoice", "Invoice Paid", "Proforma"])
def test_an_unknown_title_is_left(title: str) -> None:
    assert is_left(title, vary(title=title))
