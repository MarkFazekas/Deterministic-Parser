"""Tests of labels of Invoice / elopage inside values, of the cancelled invoice, and of the currency."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from elopage import (
    KITE,
    PLAIN,
    list_leftovers,
    list_warnings,
    read_fields,
    read_incomplete,
    vary,
)
from made_elopage import DISCOUNT, MadeRow

if TYPE_CHECKING:
    from made_elopage import Lines


def use_sign(printed: Lines) -> Lines:
    return tuple(text.replace("CHF", "$") for text in printed)


@pytest.mark.parametrize(
    "line",
    [
        "Cancellation invoice for invoice no. KITE-0007 dated 32. January 2031",
        "Cancellation invoice for invoice no. KITE-0007 due 2. January 2031",
        "Cancellation invoice for invoice no. KITE-0007",
        "Cancellation invoice for invoice no. 2. January 2031",
        "Replacement invoice for invoice no. KITE-0007 dated 2. January 2031",
    ],
)
def test_other_line_about_an_invoice_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(title="Cancellation invoice", cancelled=line))


def test_missing_cancelled_invoice_is_a_warning() -> None:
    assert list_warnings(vary(title="Cancellation invoice")) == ["cancelled_invoice_missing"]


@pytest.mark.parametrize(
    ("changes", "leftover"),
    [
        ({"shop": ("kite-shop Phone: 77",)}, "kite-shop Phone: 77"),
        ({"seller": ("Kites Test Ltd", "Tax number: 31 VAT ID XX31")}, "31 VAT ID XX31"),
        ({"seller": ("Kites Test Ltd", "VAT ID XX31 Phone: 77")}, "XX31 Phone: 77"),
        ({"buyer": ("Kim", "VAT ID: ZZ31 Phone: 77")}, "ZZ31 Phone: 77"),
        ({"buyer": ("Kim", "Hut.VAT ID 17")}, "Hut.VAT ID 17"),
        ({"number": "KITE-0031 Offer: 77"}, "KITE-0031 Offer: 77"),
        ({"number": "KITE-0031 Customer ID: 77"}, "KITE-0031 Customer ID: 77"),
        ({"customer": ("Customer ID: 5 Phone: 77",)}, "5 Phone: 77"),
        ({"customer": ("Customer email: kim@kites.example.com Phone: 77",)}, "kim@kites.example.com Phone: 77"),
        ({"payment_left": (("Transaction ID:", ("7 Phone: 77",)),)}, "7 Phone: 77"),
        ({"payment_left": (("Payment method:", ("PayPal Fee: 7",)),)}, "PayPal Fee: 7"),
        ({"payment_left": (("Bank Details:", ("Recipient: Kites IBAN XX00 BIC ABC",)),)}, "Kites IBAN XX00 BIC ABC"),
        ({"payment_right": (("Payment status:", "Paid Fee: 7"),)}, "Paid Fee: 7"),
        ({"customer": (), "payment_right": (("Customer id:", "5 Phone: 77"),)}, "5 Phone: 77"),
    ],
)
def test_second_label_on_a_line_is_never_data(changes: dict[str, Any], leftover: str) -> None:
    assert leftover in list_leftovers(vary(**changes))


@pytest.mark.parametrize("number", ["KITE-0007 dated 1. January 2031", "KITE-0007 Fee: 7", "KITE-0007 vom 7"])
def test_cancelled_number_has_no_label(number: str) -> None:
    line = f"Cancellation invoice for invoice no. {number} dated 2. January 2031"

    assert line in list_leftovers(vary(title="Cancellation invoice", cancelled=line))


def test_unknown_currency_of_the_total_is_named() -> None:
    failure = read_incomplete(vary(total="72,10 kr")).failure

    assert failure is not None
    assert '"kr" at the total is not a currency' in failure


def test_text_below_a_discount_is_read() -> None:
    discount = replace(DISCOUNT, details=("Only this week",))

    fields = read_fields(vary(rows=(KITE, discount)))
    item = fields["items"][0]

    assert item["adjustments"][0]["details"] == "Only this week"


SHARED_SIGN = vary(
    rows=(
        MadeRow(numbers=use_sign(KITE.numbers)),
        MadeRow(position="", numbers=use_sign(DISCOUNT.numbers)),
    ),
    total="72,10 $",
    rates=(use_sign(PLAIN.rates[0]),),
    sums=use_sign(PLAIN.sums),
)


def test_shared_currency_sign_gives_no_currency() -> None:
    invoice = replace(SHARED_SIGN, has_payment=False)

    assert "currency" not in read_fields(invoice)
    assert list_warnings(invoice) == ["ambiguous_currency"]


def test_code_on_the_payment_page_tells_the_currency() -> None:
    invoice = replace(SHARED_SIGN, payment_right=(("Total:", "72,10 USD"),))
    fields = read_fields(invoice)

    assert (fields["currency_symbol"], fields["currency"]) == ("$", "USD")
    assert not list_warnings(invoice)


@pytest.mark.parametrize("paid", ["72,10 CHF", "72,11 USD"])
def test_other_total_on_the_payment_page_is_a_leftover(paid: str) -> None:
    invoice = replace(SHARED_SIGN, payment_right=(("Total:", paid),))

    assert list_leftovers(invoice) == [paid]


def test_unknown_label_in_an_address_is_a_warning() -> None:
    changed = vary(buyer=("Kim Placeholder", "Phone: 77", "VAT ID: ZZ31"))
    fields = read_fields(changed)

    assert (fields["buyer"], fields["buyer_vat_id"]) == ("Kim Placeholder\nPhone: 77", "ZZ31")
    assert list_warnings(changed) == ["labelled_line_in_text"]
