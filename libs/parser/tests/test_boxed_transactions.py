"""Tests of version 0002 of Invoice / Transaction Details with made-up pages; the samples are in `cases`.

The versions share their code, so what is the same in both, such as the forms of the values, is tested with version 0001.
"""

from dataclasses import replace
from itertools import combinations, repeat
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from boxed_transactions import (
    PLAIN,
    SHORT,
    VERSION,
    leave_out_fields,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    without,
)
from made_transactions import PAGE_BREAK, STATUS
from transaction_details import FIELDS
from transaction_details import PLAIN as LATER_DESIGN
from transaction_details import read_complete as read_later_design

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_transactions import MadeItem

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
MORE = 6
BEADS: MadeItem = (("-",), ("Beads",), "1", "$0,00 USD", "$0,00 USD")


def test_plain_page() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


def test_each_design_has_its_version() -> None:
    later = read_later_design(LATER_DESIGN).schema_version

    assert later.version != VERSION
    assert read_complete(PLAIN).schema_version.version == VERSION


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    made = vary(**dict.fromkeys(missing, ()))
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(made) == without(*empty)
    # The page has a total of the purchase in any case.
    assert bool(list_warnings(made)) == ("items" in missing)


@pytest.mark.parametrize("missing", FIELD_COMBINATIONS, ids=" ".join)
def test_fields_move_up_when_one_is_missing(missing: tuple[str, ...]) -> None:
    empty = [field for label in missing for field in FIELD_NAMES[label]]

    assert read_fields(leave_out_fields(*missing)) == without(*empty)


def test_page_with_the_amounts_only() -> None:
    amounts = replace(SHORT, receiver=(), receiver_status="", help_text="")
    fields = read_fields(replace(amounts, title="", fields=(), gross_place=0))

    assert "gross_amount" in fields
    assert "net_amount" in fields
    assert fields.items() <= FIELDS.items()


def test_page_without_a_discount() -> None:
    rows = list(PLAIN.rows)
    rows.remove(("Discount", "$2,25 USD"))

    assert read_fields(vary(rows=tuple(rows))) == without("discount")


@pytest.mark.parametrize("scale", [0.5, 0.8, 1.05])
def test_print_at_another_scale(scale: float) -> None:
    assert read_fields(replace(SHORT, scale=scale)) == SHORT_FIELDS


def test_header_and_footer_of_a_browser() -> None:
    header = ((24, 16, "6/4/31, 3:09 PM", 8), (260, 16, "Sample Pay", 8))
    footer = ((24, 818, "https://pay.example/17", 8), (560, 818, "1/1", 8))

    assert read_fields(vary(extra=(*header, *footer))) == FIELDS


# Pages


def test_items_on_two_pages() -> None:
    first, second = PLAIN.items
    moved = ((f"{PAGE_BREAK}-",), *second[1:])

    assert read_fields(vary(items=(first, moved))) == FIELDS


def test_total_of_the_order_on_the_next_page() -> None:
    label, total = PLAIN.order_total

    assert read_fields(vary(order_total=(PAGE_BREAK + label, total))) == FIELDS


@pytest.mark.parametrize("number", range(1, len(PLAIN.rows)))
def test_each_row_can_be_the_first_of_a_page(number: int) -> None:
    rows = list(PLAIN.rows)
    label, amount = rows[number]
    rows[number] = (PAGE_BREAK + label, amount)

    assert read_fields(vary(rows=tuple(rows))) == FIELDS


@pytest.mark.parametrize("name", ["order_heading", "rows_heading", "receiver_status", "help_text"])
def test_each_part_can_start_a_page(name: str) -> None:
    text = getattr(PLAIN, name)

    assert read_fields(vary(**{name: PAGE_BREAK + text})) == FIELDS


def test_many_items() -> None:
    printed = (*PLAIN.items, *repeat(BEADS, MORE))
    items = read_fields(vary(tracking=(), items=printed))["items"]

    assert isinstance(items, list)
    assert len(items) == len(PLAIN.items) + MORE
