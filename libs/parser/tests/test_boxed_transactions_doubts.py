"""Tests of what is not certain in version 0002 of Invoice / Transaction Details, so that it stays a leftover."""

from typing import TYPE_CHECKING

import pytest
from boxed_transactions import (
    MOMENT,
    PLAIN,
    add_fields,
    is_left,
    vary,
    vary_field,
)
from made_boxed_transactions import FIELD_COLUMNS
from made_transactions import STATUS
from transaction_details import AGREEMENT, NOTE, REASON

if TYPE_CHECKING:
    from made_transactions import MadeField, MadeRow

DATE, TYPE, TRANSACTION, *BELOW = PLAIN.fields
PRINTED_STATUS, PRINTED_ID = BELOW
LABELS = tuple(name for name, _ in PLAIN.fields)
ROW_COUNT = len(PLAIN.rows)
RETURNS = (
    "Refunded",
    "Partially refunded",
    "Reversed",
    "Canceled",
    "Pending",
    "Voided",
    "On hold",
    "Received",
    "Currency conversion",
)


# Payments that came back, did not go through, came in or were converted


@pytest.mark.parametrize("word", RETURNS)
def test_payment_that_is_not_complete(word: str) -> None:
    assert is_left(word, vary_field(STATUS, word))
    assert is_left(word, vary_field(STATUS, "Completed", word))
    assert is_left(word, vary_field("Transaction type", word))
    assert is_left(word, vary(title=f"Payment sent to Maple Test Goods {word}"))


@pytest.mark.parametrize("word", RETURNS)
def test_return_beside_the_other_texts(word: str) -> None:
    assert is_left(word, vary(address=(*PLAIN.address, word)))
    assert is_left(word, vary(tracking=(f"The payment is {word}.",)))


@pytest.mark.parametrize("title", ["Refund from Maple Test Goods", "Payment received from Maple Test Goods"])
def test_title_of_another_kind_of_page(title: str) -> None:
    assert is_left(title, vary(title=title))


def test_money_that_came_in() -> None:
    assert is_left("$55,10 USD", vary(gross="$55,10 USD"))


@pytest.mark.parametrize("state", ["Not confirmed", "Confirmed Refunded", "Confirmed 7", "ConfirmedPaid"])
def test_other_state_of_the_address(state: str) -> None:
    assert is_left(state, vary(address=("Sam Placeholder", state)))


@pytest.mark.parametrize(
    "label", ["Refund Amount", "Currency Conversion", "Deposit", "Refunded Transaction Fee", "Late fee"]
)
@pytest.mark.parametrize("place", [2, ROW_COUNT])
def test_unknown_row(label: str, place: int) -> None:
    rows: list[MadeRow] = list(PLAIN.rows)
    rows.insert(place, (label, "-$1,00 USD"))

    assert is_left(label, vary(rows=tuple(rows)))


# Fields


@pytest.mark.parametrize(
    ("label", "lines"),
    [
        ("Date", (*MOMENT, "Paid")),
        ("Date", (MOMENT[0], "PM CET 7")),
        ("Date", ("32 October 2031 at 3:07:08", "PM CET")),
        ("Date", ("04 October 2031",)),
        ("Date", ("10/04/2031",)),
        # The line would have had space for the next word.
        ("Date", ("04 October 2031", "at 3:07:08 PM CET")),
        ("Transaction type", ("Checkout 7",)),
        ("Transaction type", ("Checkout Reason",)),
        ("Transaction ID", ("TEST0TRANSACTION1 7",)),
        ("Transaction ID", ("03.04.2031",)),
        (STATUS, ("Completed 7",)),
        ("Invoice ID", ("Paid",)),
        ("Invoice ID", ("T-501 88",)),
        ("Invoice ID", ("T-501 Fax: 23",)),
        ("Invoice ID", ("03/04/2031",)),
    ],
)
def test_value_in_another_form(label: str, lines: tuple[str, ...]) -> None:
    assert is_left(lines[-1], vary_field(label, *lines))


@pytest.mark.parametrize("label", LABELS)
def test_digit_below_a_field(label: str) -> None:
    lines = dict(PLAIN.fields)[label]

    assert is_left("7", vary_field(label, *lines, "7"))


@pytest.mark.parametrize("left", FIELD_COLUMNS)
@pytest.mark.parametrize("top", [121, 128, 155])
def test_stray_text_below_the_fields(left: float, top: float) -> None:
    assert is_left("7", vary(extra=((left, top, "7", 9),)))


@pytest.mark.parametrize("label", LABELS)
@pytest.mark.parametrize("wording", ["Refund ID", "Case number"])
def test_other_label_of_a_field(label: str, wording: str) -> None:
    lines = dict(PLAIN.fields)[label]

    assert is_left(wording, vary_field(label, *lines, new_label=wording))


def test_other_label_of_the_gross_amount() -> None:
    assert is_left("Net amount", vary(gross_label="Net amount"))


@pytest.mark.parametrize("field", [AGREEMENT, REASON, NOTE])
def test_field_that_only_the_later_design_has(field: MadeField) -> None:
    label, _ = field

    assert is_left(label, add_fields(field))


@pytest.mark.parametrize(
    ("fields", "unclear"),
    [
        # It does not have the form of a transaction ID.
        ((DATE, TYPE, PRINTED_ID, PRINTED_STATUS), "T-501"),
        # It stands where the seller's is, but there is no transaction ID.
        ((DATE, TYPE, PRINTED_STATUS, ("Invoice ID", ("TEST0TRANSACTION1",))), "TEST0TRANSACTION1"),
        # It could be the ID of another transaction.
        ((DATE, TYPE, TRANSACTION, PRINTED_STATUS, ("Invoice ID", ("TEST0TRANSACTION2",))), "TEST0TRANSACTION2"),
        ((DATE, TRANSACTION, TYPE, PRINTED_STATUS), "Checkout"),
    ],
)
def test_fields_in_another_order(fields: tuple[MadeField, ...], unclear: str) -> None:
    assert is_left(unclear, vary(fields=fields))


@pytest.mark.parametrize(
    "text", ["Memo", "Item", "Gross amount", "Sam@maple.example", "https://maple.example", "$ USD"]
)
def test_other_value_where_any_word_can_stand(text: str) -> None:
    assert is_left(text, vary_field("Transaction type", text))


@pytest.mark.parametrize("text", ["Memo", "Gross amount", "$ USD"])
def test_other_value_behind_the_status(text: str) -> None:
    assert is_left(text, vary_field(STATUS, f"Completed {text}"))


@pytest.mark.parametrize("text", ["55.10", "-$55,10", "4-Oct-2031", "sam7@maple.example", "https://maple.example/7"])
def test_other_value_instead_of_an_invoice_id(text: str) -> None:
    assert is_left(text, vary_field("Invoice ID", text))
