"""Tests of the schema Invoice / Transaction Details with made-up pages; the samples are in `cases`."""

from dataclasses import replace
from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from made_transactions import PAGE_BREAK, STATUS
from transaction_details import (
    ACTIVITY,
    AGREEMENT,
    BRUSH,
    FIELDS,
    NOTE,
    PLAIN,
    REASON,
    SHORT,
    TILE,
    add_fields,
    list_warnings,
    read_fields,
    vary,
    vary_field,
    without,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

SHORT_FIELDS = without("billing_address", "billing_address_status", "items", "order_total")
# The parts of the page that can be missing, and the fields that are empty then.
EMPTY_FIELDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "title": ("title",),
        "address": ("billing_address", "billing_address_status"),
        "tracking": (),
        "items": ("items", "order_total"),
        "receiver_status": ("receiver_status",),
        "help_text": (),
    }
)
PARTS = tuple(EMPTY_FIELDS)
PAIRS = tuple(combinations(PARTS, 2))
COMBINATIONS = (*combinations(PARTS, 1), *PAIRS, PARTS)
FIELD_NAMES: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "Date": ("transaction_date", "transaction_time", "time_zone"),
        "Transaction type": ("transaction_type",),
        STATUS: ("transaction_status",),
        "Invoice ID": ("invoice_number",),
    }
)
FIELD_COMBINATIONS = (*combinations(FIELD_NAMES, 1), *combinations(FIELD_NAMES, 2))


def test_plain_page() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    made = vary(**dict.fromkeys(missing, ()))
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(made) == without(*empty)
    # The page has a total of the purchase in any case.
    assert bool(list_warnings(made)) == ("items" in missing)


@pytest.mark.parametrize("missing", FIELD_COMBINATIONS, ids=" ".join)
def test_fields_move_up_when_one_is_missing(missing: tuple[str, ...]) -> None:
    fields = dict(PLAIN.fields)
    empty: list[str] = []
    for label in missing:
        fields.pop(label)
        empty.extend(FIELD_NAMES[label])

    made = vary(fields=tuple(fields.items()))

    assert read_fields(made) == without(*empty)


def test_page_with_the_amounts_only() -> None:
    amounts = replace(SHORT, receiver=(), receiver_status="", help_text="")
    fields = read_fields(replace(amounts, title="", fields=()))

    assert "gross_amount" in fields
    assert "net_amount" in fields
    assert fields.items() <= FIELDS.items()


def test_page_with_every_part() -> None:
    made = replace(
        SHORT,
        fields=(*PLAIN.fields, AGREEMENT, REASON, NOTE),
        activities=(ACTIVITY,),
        link="Read the terms of the agreement",
        card=("Card and the Processor Response Details", "Card check: passed"),
        memo=("Two tiles", "and a brush"),
    )
    activity = {
        "day": "2031-10-03",
        "kind": "Authorization to Maple Test Goods in\nPlaceholder Town",
        "details": "Held",
        "gross_amount": "-55.10",
        "fee_amount": "0.00",
        "net_amount": "-55.10",
    }

    assert read_fields(made) == {
        **SHORT_FIELDS,
        "billing_agreement_id": "B-TEST0AGREEMENT01",
        "reason": "Billing Agreement",
        "note": "Please ring twice.",
        "activities": [activity],
        "card_details": "Card check: passed",
        "memo": "Two tiles\nand a brush",
    }
    message = "The page has no items, so they add up to 0.00, but the total of the purchase is -49.05."
    assert list_warnings(made) == [message]


@pytest.mark.parametrize("scale", [0.5, 0.8, 1.05])
def test_print_at_another_scale(scale: float) -> None:
    assert read_fields(replace(SHORT, scale=scale)) == SHORT_FIELDS


def test_header_and_footer_of_a_browser() -> None:
    header = ((24, 16, "6/4/31, 3:09 PM", 8), (260, 16, "Sample Pay", 8))
    footer = ((24, 818, "https://pay.example/17", 8), (560, 818, "1/1", 8))

    assert read_fields(vary(extra=(*header, *footer))) == FIELDS


@pytest.mark.parametrize(
    "title",
    [
        "Payment Sent",
        "Invoice Sent",
        "Recurring Sent",
        "Invoice",
        "Invoice from Maple Test Goods",
        "Invoice from to Maple Test Goods",
    ],
)
def test_title_of_a_payment_that_was_sent(title: str) -> None:
    assert read_fields(vary(title=title)) == {**FIELDS, "title": title}


def test_another_name_in_the_title_is_a_warning() -> None:
    warnings = list_warnings(vary(title="Payment sent to Cedar Test Goods"))

    assert warnings == ["The name in the title is not that of the receiver."]


def test_label_of_the_note_that_wraps() -> None:
    made = add_fields(("Note to Maple", ("Test Goods", "Please ring twice.")))

    assert read_fields(made) == {**FIELDS, "note": "Please ring twice."}


def test_time_zone_on_the_next_line() -> None:
    fields = read_fields(vary_field("Date", "24 December 2031 at 12:07:08 AM", "CET"))

    assert fields == {**FIELDS, "transaction_date": "2031-12-24", "transaction_time": "00:07:08"}


def test_invoice_id_that_wraps() -> None:
    lines = ("4f7aa0c1-22d3-4e54-9c65-", "98d7e6f5a4b3")

    fields = read_fields(vary_field("Invoice ID", *lines))

    assert fields["invoice_number"] == "\n".join(lines)


def test_cells_that_wrap() -> None:
    name = (
        "A pottery tile with a very long name, painted by",
        "hand, which does not fit on one line of its wide",
        "column",
    )
    items = (
        (("Item # QA-", "70010000"), name, "2", "$21,30 USD", "$42,60 USD"),
        (("Item #", "700200000000"), ("Brush",), "1", "$6,45 USD", "$6,45 USD"),
    )

    assert read_fields(vary(items=items))["items"] == [
        {**TILE, "item_id": "QA-\n70010000", "name": "\n".join(name)},
        {**BRUSH, "item_id": "700200000000"},
    ]


def test_address_without_a_status() -> None:
    fields = read_fields(vary(address=("Sam Placeholder", "Nowhere")))

    assert fields == {**without("billing_address_status"), "billing_address": "Sam Placeholder\nNowhere"}


def test_unknown_label_in_the_address_is_a_warning() -> None:
    made = vary(address=("Sam Placeholder", "VAT Number: 17", "Nowhere"))
    message = '"VAT Number: 17" looks like a label with a value. It is returned as a part of the text around it.'

    assert read_fields(made)["billing_address"] == "Sam Placeholder\nVAT Number: 17\nNowhere"
    assert list_warnings(made) == [message]


# Pages


def test_items_on_two_pages() -> None:
    first, second = PLAIN.items
    moved = ((f"{PAGE_BREAK}-",), *second[1:])

    assert read_fields(vary(items=(first, moved))) == FIELDS


def test_total_of_the_order_on_the_next_page() -> None:
    label, total = PLAIN.order_total

    assert read_fields(vary(order_total=(PAGE_BREAK + label, total))) == FIELDS


@pytest.mark.parametrize("number", range(len(PLAIN.rows)))
def test_each_row_can_be_the_first_of_a_page(number: int) -> None:
    rows = list(PLAIN.rows)
    label, amount = rows[number]
    rows[number] = (PAGE_BREAK + label, amount)

    assert read_fields(vary(rows=tuple(rows))) == FIELDS


@pytest.mark.parametrize("name", ["order_heading", "rows_heading", "receiver_status", "help_text"])
def test_each_part_can_start_a_page(name: str) -> None:
    text = getattr(PLAIN, name)

    assert read_fields(vary(**{name: PAGE_BREAK + text})) == FIELDS
