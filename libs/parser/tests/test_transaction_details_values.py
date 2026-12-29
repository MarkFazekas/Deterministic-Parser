"""Tests of the values of Invoice / Transaction Details: the IDs, the amounts, the free texts and what does not add up."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from transaction_details import (
    NOTE,
    PLAIN,
    SHORT,
    is_left,
    list_warnings,
    read_fields,
    vary,
    vary_activity,
    vary_row,
    without,
)

if TYPE_CHECKING:
    from made_transactions import MadeField, MadeTransaction

DATE, TYPE, TRANSACTION, *BELOW = PLAIN.fields
STATUS, PRINTED_ID = BELOW
MOVED = ("Invoice ID", ("TEST0TRANSACTION1",))
OTHER = ("Invoice ID", ("TEST0TRANSACTION2",))


def _make_beads(quantity: str, price: str, subtotal: str) -> MadeTransaction:
    price_text, subtotal_text = f"{price} USD", f"{subtotal} USD"
    beads = (("-",), ("Beads",), quantity, price_text, subtotal_text)
    return vary(items=(beads,))


def test_transaction_id_with_the_other_label() -> None:
    made = vary(fields=(DATE, TYPE, MOVED, STATUS))
    message = (
        '"TEST0TRANSACTION1" is printed as the invoice ID, but it stands where the transaction ID is missing. It is '
        "returned as the transaction ID."
    )

    assert read_fields(made) == without("invoice_number")
    assert list_warnings(made) == [message]


@pytest.mark.parametrize(
    ("fields", "unclear"),
    [
        # It does not have the form of a transaction ID.
        ((DATE, TYPE, PRINTED_ID, STATUS), "T-501"),
        # It stands behind the status, where the seller's is, but there is no transaction ID.
        ((DATE, TYPE, STATUS, MOVED), "TEST0TRANSACTION1"),
        ((DATE, TYPE, STATUS, PRINTED_ID), "T-501"),
        # Without a status, nothing tells whose it is.
        ((DATE, TYPE, MOVED), "TEST0TRANSACTION1"),
        # It could be the ID of another transaction.
        ((DATE, TYPE, TRANSACTION, STATUS, OTHER), "TEST0TRANSACTION2"),
    ],
)
def test_unclear_invoice_id_is_left(fields: tuple[MadeField, ...], unclear: str) -> None:
    assert is_left(unclear, vary(fields=fields))


@pytest.mark.parametrize("sign", ["-", ""])
def test_total_of_the_purchase_keeps_its_sign(sign: str) -> None:
    made = vary_row("Purchase Total", f"{sign}$49,05 USD")

    assert read_fields(made)["purchase_total"] == f"{sign}49.05"
    assert not list_warnings(made)


def test_thousands() -> None:
    price = "$12 500,50 USD"
    made = vary(
        gross=f"-{price}",
        items=((("-",), ("Kiln",), "1", price, price),),
        order_total=("Purchase Total", price),
        rows=(
            ("Purchase Total", "$12500,50 USD"),
            ("Gross Amount", f"-{price}"),
            ("Transaction Fee", "$0,00 USD"),
            ("Net Amount", f"-{price}"),
        ),
    )
    fields = read_fields(made)

    assert fields["gross_amount"] == "-12500.50"
    assert fields["purchase_total"] == "12500.50"
    assert fields["fee_name"] == "Transaction Fee"
    assert not list_warnings(made)


@pytest.mark.parametrize(
    ("printed", "quantity", "subtotal"),
    [
        ("1 000", "1000", "$100,00"),
        ("1000", "1000", "$100,00"),
        ("12 345,5", "12345.5", "$1 234,55"),
        ("1 234 567", "1234567", "$123 456,70"),
    ],
)
def test_thousands_of_an_item(printed: str, quantity: str, subtotal: str) -> None:
    items: Any = read_fields(_make_beads(printed, "$0,10", subtotal))["items"]

    assert [item["quantity"] for item in items] == [quantity]


@pytest.mark.parametrize(
    ("printed", "price", "subtotal"),
    [
        # Two numbers beside each other: the first one fits the subtotal.
        ("2 150", "$0,07", "$0,14"),
        ("1 000", "$49,05", "$49,05"),
        # Nothing tells whether it is one number.
        ("1 000", "$0,00", "$0,00"),
        ("10 00", "$0,10", "$100,00"),
        ("1 0000", "$0,10", "$1 000,00"),
        ("1234 567", "$0,10", "$123 456,70"),
        ("0 100", "$0,10", "$10,00"),
    ],
)
def test_numbers_that_are_not_one_quantity(printed: str, price: str, subtotal: str) -> None:
    assert is_left("Beads", _make_beads(printed, price, subtotal))


def test_page_without_an_order() -> None:
    fee, net = PLAIN.rows[-2:]
    service = ("Please ring twice.", "-$55,10 USD")
    with_note = replace(SHORT, fields=(*PLAIN.fields, NOTE))
    fields = read_fields(replace(with_note, rows=(service, fee, net)))

    assert fields["service"] == "Please ring twice."
    assert fields["service_amount"] == "-55.10"
    assert "gross_amount_in_details" not in fields


def test_price_with_more_decimals_than_printed() -> None:
    assert not list_warnings(_make_beads("30", "$1,64", "$49,05"))


@pytest.mark.parametrize(
    ("made", "message"),
    [
        (
            vary_row("Gross Amount", "-$55,20 USD"),
            "The gross amount at the top is -55.10, but the one in the details is -55.20.",
        ),
        (
            vary_row("Sales Tax", "-$3,20 USD"),
            "The gross amount at the top is -55.10, but the rows of the details add up to -55.20.",
        ),
        (
            vary_row("Net Amount", "-$55,20 USD"),
            "The gross amount with the fee is -55.10, but the net amount is -55.20.",
        ),
        (
            vary_row("Purchase Total", "-$49,15 USD"),
            "The total of the order is 49.05, but the total of the purchase is 49.15.",
        ),
        (
            vary(order_total=("Purchase Total", "$49,15 USD")),
            "The items add up to 49.05, but the total of the order is 49.15.",
        ),
        (
            vary(items=((("-",), ("Tile",), "3", "$2,00 USD", "$49,05 USD"),)),
            "The price of item 1 times its quantity is 6.00, but its subtotal is 49.05.",
        ),
        (
            vary_activity(3, ("-$55,10 USD", "$0,00 USD", "-$55,30 USD")),
            "The gross amount of activity 1 with the fee is -55.10, but its net amount is -55.30.",
        ),
        (
            vary_activity(3, ("-$55,30 USD", "$0,00 USD", "-$55,30 USD")),
            "The gross amount at the top is -55.10, but the nearest one in the transaction activity is -55.30.",
        ),
    ],
)
def test_contradiction_is_a_warning(made: MadeTransaction, message: str) -> None:
    assert message in list_warnings(made)


@pytest.mark.parametrize("name", ["invoice@hut.example", "Item-Tools Ltd", "Date & Sons Ltd", "Type Works Ltd"])
def test_name_that_starts_like_a_label(name: str) -> None:
    fields = read_fields(vary(address=(name, "Nowhere"), receiver=(name,)))

    assert fields["billing_address"] == f"{name}\nNowhere"
    assert fields["receiver"] == name


@pytest.mark.parametrize("text", ["Invoice 17 for two tiles", "Item 7", "Details: ring twice"])
def test_usual_word_in_a_text_of_the_buyer(text: str) -> None:
    label, _ = NOTE
    note = (label, (text,))
    with_note = (*PLAIN.fields, note)
    fields = read_fields(replace(SHORT, fields=with_note, memo=(text,)))

    assert fields["note"] == text
    assert fields["memo"] == text
