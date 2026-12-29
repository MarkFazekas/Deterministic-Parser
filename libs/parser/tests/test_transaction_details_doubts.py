"""Tests of what is not certain in the pages of Invoice / Transaction Details, so that it stays a leftover."""

from typing import TYPE_CHECKING

import pytest
from made_transactions import STATUS
from transaction_details import (
    AGREEMENT,
    NOTE,
    PLAIN,
    REASON,
    add_fields,
    is_left,
    vary,
    vary_activity,
    vary_field,
)

if TYPE_CHECKING:
    from made_transactions import MadeRow

DATE, TYPE, TRANSACTION, *BELOW = PLAIN.fields
LABELS = tuple(name for name, _ in PLAIN.fields)
ROW_COUNT = len(PLAIN.rows)
MOMENT = "04 October 2031 at 3:07:08 PM CET"


# Refunds and conversions, of which no page is known


@pytest.mark.parametrize(
    "title",
    ["Refund from Maple Test Goods", "Payment received from Maple Test Goods", "Partial refund", "Payment refunded"],
)
def test_title_of_another_kind_of_page(title: str) -> None:
    assert is_left(title, vary(title=title))


def test_money_that_came_in() -> None:
    assert is_left("$55,10 USD", vary(gross="$55,10 USD"))


@pytest.mark.parametrize(
    "status",
    [
        "Refunded",
        "Partially refunded",
        "Pending",
        "Completed Refunded",
        "Reversed",
        "Completed Voided",
        "Completed Void",
        "Completed Expired",
        "Completed On hold",
        "Completed Received",
    ],
)
def test_status_of_a_payment_that_came_back(status: str) -> None:
    assert is_left(status, vary_field(STATUS, status))


@pytest.mark.parametrize(
    "kind", ["Refund", "Reversed Payment", "Currency Conversion", "Payment received", "Payment on hold", "Voided"]
)
def test_type_of_another_transaction(kind: str) -> None:
    assert is_left(kind, vary_field("Transaction type", kind))
    assert is_left(kind, vary_activity(1, (kind,)))


@pytest.mark.parametrize(
    "label", ["Refund Amount", "Currency Conversion", "Deposit", "Refunded Transaction Fee", "Late fee"]
)
@pytest.mark.parametrize("place", [2, ROW_COUNT])
def test_unknown_row(label: str, place: int) -> None:
    rows: list[MadeRow] = list(PLAIN.rows)
    rows.insert(place, (label, "-$1,00 USD"))

    assert is_left(label, vary(rows=tuple(rows)))


# Values with something beside them, or in another form


@pytest.mark.parametrize(
    ("label", "text"),
    [
        ("Date", f"{MOMENT} Paid"),
        ("Date", f"{MOMENT} 7"),
        ("Date", "32 October 2031 at 3:07:08 PM CET"),
        ("Date", "04 October 2031 at 13:07:08 PM CET"),
        ("Date", "04 October 2031 at 3:07:08 PM"),
        ("Date", "04 October 2031"),
        ("Date", "10/04/2031"),
        ("Transaction type", "Checkout 7"),
        ("Transaction type", "Checkout Paid"),
        ("Transaction type", "Checkout Reason"),
        ("Transaction type", "Checkout Fax: 23"),
        ("Transaction ID", "TEST0TRANSACTION1 7"),
        ("Transaction ID", "TRANSACTIONS"),
        ("Transaction ID", "03.04.2031"),
        (STATUS, "Completed 7"),
        # Other values where any word or code can stand.
        ("Transaction type", "Memo"),
        ("Transaction type", "Sam@maple.example"),
        ("Invoice ID", "55.10"),
        ("Invoice ID", "sam7@maple.example"),
        ("Invoice ID", "Paid"),
        ("Invoice ID", "T-501 Paid"),
        ("Invoice ID", "T-501 88"),
        ("Invoice ID", "T-501 Reason"),
        ("Invoice ID", "T-501 Phone: 23"),
        ("Invoice ID", "03/04/2031"),
        ("Invoice ID", "2031-03-04"),
    ],
)
def test_value_in_another_form(label: str, text: str) -> None:
    assert is_left(text, vary_field(label, text))


@pytest.mark.parametrize("label", LABELS)
def test_digit_below_a_field(label: str) -> None:
    lines = dict(PLAIN.fields)[label]

    assert is_left("7", vary_field(label, *lines, "7"))


def test_word_below_the_date() -> None:
    assert is_left("PAID", vary_field("Date", "24 December 2031 at 12:07:08 AM", "PAID"))


@pytest.mark.parametrize("left", [177.75, 305, 436.25])
@pytest.mark.parametrize("top", [125, 152, 168.5])
def test_stray_text_below_the_fields(left: float, top: float) -> None:
    assert is_left("7", vary(extra=((left, top, "7", 7),)))


@pytest.mark.parametrize("label", LABELS)
@pytest.mark.parametrize("wording", ["Refund ID", "Case number", "Order date"])
def test_other_label_of_a_field(label: str, wording: str) -> None:
    lines = dict(PLAIN.fields)[label]

    assert is_left(wording, vary_field(label, *lines, new_label=wording))


def test_fields_in_another_order() -> None:
    assert is_left("Checkout", vary(fields=(DATE, TRANSACTION, TYPE, *BELOW)))
    assert is_left("Reason", add_fields(REASON, AGREEMENT))


def test_field_that_is_printed_twice() -> None:
    assert is_left("T-502", add_fields(("Invoice ID", ("T-502",))))


def test_other_label_of_the_gross_amount() -> None:
    assert is_left("Net amount", vary(gross_label="Net amount"))


@pytest.mark.parametrize("name", ["Note to Somebody Else", "Note to"])
def test_note_to_an_unknown_name(name: str) -> None:
    _, note = NOTE

    assert is_left(note[0], add_fields((name, note)))


def test_label_in_the_note() -> None:
    label, note = NOTE

    assert is_left("Invoice ID 17", add_fields((label, (*note, "Invoice ID 17"))))
