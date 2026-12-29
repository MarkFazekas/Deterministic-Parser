"""Tests of the blue design of Invoice / billingo: optional parts, the logo, the order of the texts and pages.

The samples are in `cases`.
"""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from billingo_blue import LANTERN, PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo_blue import CODE_ROW, PAGE_BREAK

if TYPE_CHECKING:
    from made_billingo import MadeRow

NOTED = replace(LANTERN, note=("Green", "With a glass door"))
TWO_PAGES = (LANTERN, PAGE_BREAK, CODE_ROW)
ISSUE, SUPPLY, DUE, METHOD = PLAIN.details


def test_every_field_is_read() -> None:
    fields = read_fields(PLAIN)

    assert fields.pop("items") == [
        {
            "name": "Tin lantern",
            "quantity": "4",
            "unit": "pcs",
            "unit_price": "1819",
            "net": "7276",
            "vat_rate": "15",
            "gross": "8367",
        },
        {
            "name": "Wrapping",
            "quantity": "1",
            "unit": "pcs",
            "unit_price": "417",
            "net": "417",
            "vat_code": "XMT",
            "gross": "417",
        },
    ]
    assert fields == {
        "title": "ELECTRONIC INVOICE",
        "kind": "invoice",
        "invoice_number": "LAN-2032-17",
        "issue_date": "2032-01-17",
        "supply_date": "2032-01-15",
        "due_date": "2032-01-31",
        "payment_method": "Bank transfer",
        "seller_name": "Lanterns Test Ltd",
        "seller_address": "Sample Harbour\n17 Invented Quay\n00017",
        "seller_tax_number": "70000017-7-17",
        "seller_registration_number": "17-70-000017",
        "seller_eu_tax_number": "EX70000017",
        "bank_account": "70000017-17000007",
        "iban": "EX82-70000017-17000007-00000017",
        "bank_name": "Invented Bank",
        "swift": "SAMPLE17",
        "buyer_name": "Kim Placeholder",
        "buyer_address": "Test Harbour\n5 Made-up Pier\n00025",
        "buyer_tax_number": "20000025-2-25",
        "net_total": "7693",
        "vat_rates": [{"rate": "15", "vat": "1091"}, {"name": "XMT", "vat": "0"}],
        "total": "8784",
        "currency": "HUF",
        "currency_symbol": "Ft",
        "comment": "Keep the glass dry.",
        "stamp": "PAID",
    }
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("has_logo", [False, True])
@pytest.mark.parametrize("is_reversed", [False, True])
@pytest.mark.parametrize("rows", [PLAIN.rows, TWO_PAGES])
def test_logo_and_order_of_the_texts_change_nothing(
    rows: tuple[MadeRow | str, ...], *, has_logo: bool, is_reversed: bool
) -> None:
    """Some files have the totals before the rows."""
    changed = vary(rows=rows, has_logo=has_logo, is_reversed=is_reversed)

    assert read_fields(changed) == read_fields(PLAIN)
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    ("changes", "missing"),
    [
        ({"number": ()}, {"invoice_number"}),
        ({"comment": ()}, {"comment"}),
        ({"stamp": ""}, {"stamp"}),
        ({"comment": (), "stamp": ""}, {"comment", "stamp"}),
        ({"legal": ()}, set[str]()),
        ({"service": ()}, set[str]()),
        ({"legal": (), "service": ()}, set[str]()),
        ({"buyer_address": PLAIN.buyer_address[:-1]}, {"buyer_tax_number"}),
        ({"buyer_address": ()}, {"buyer_tax_number", "buyer_address"}),
        ({"seller_address": (), "seller": ()}, {"seller_address", "seller_tax_number"}),
        ({"details": (None, SUPPLY, DUE, METHOD)}, {"issue_date"}),
        ({"details": (ISSUE, None, DUE, METHOD)}, {"supply_date"}),
        ({"details": (ISSUE, SUPPLY, None, METHOD)}, {"due_date"}),
        ({"details": (ISSUE, SUPPLY, DUE, None)}, {"payment_method"}),
        ({"details": (None, None, None, METHOD)}, {"issue_date", "supply_date", "due_date"}),
        ({"details": (None,) * 4}, {"issue_date", "supply_date", "due_date", "payment_method"}),
    ],
)
def test_optional_part_may_be_missing(changes: dict[str, Any], missing: set[str]) -> None:
    changed = vary(**changes)

    fields = read_fields(changed)
    assert missing <= read_fields(PLAIN).keys()
    assert not missing & fields.keys()
    assert not list_warnings(changed)


@pytest.mark.parametrize("place", range(len(PLAIN.seller)))
def test_every_number_of_the_seller_may_be_missing(place: int) -> None:
    one = PLAIN.seller[place]
    others = tuple(row for row in PLAIN.seller if row != one)
    without_it = read_fields(vary(seller=others)).keys()
    only_it = read_fields(vary(seller=(one,))).keys()
    everything = read_fields(PLAIN).keys()

    assert len(everything - without_it) == 1
    assert everything - without_it < only_it


def test_notes_are_returned() -> None:
    texts = {text.name: text.text for text in read_complete(PLAIN).variable_texts}

    assert texts == {
        "page_numbers": "1/1",
        "legal_note": "Keep this with the lantern.",
        "service_note": "Lantern Billing printed this.",
    }


@pytest.mark.parametrize("name", ["legal", "service"])
def test_note_with_a_label_is_a_leftover(name: str) -> None:
    note = "DUE DATE: 2032. 01. 15."

    assert list_leftovers(vary(**{name: (note,)})) == [note]


@pytest.mark.parametrize("left", [38.4, 455.4])
@pytest.mark.parametrize("top", [770, 806])
def test_text_beside_or_below_a_note_is_a_leftover(left: float, top: float) -> None:
    stray = (1, left, top, "Paid", 6)

    assert list_leftovers(vary(extra=(stray,)))


def test_document_without_items_is_read() -> None:
    nothing = "0 Ft"
    empty = vary(rows=(), rates=(), net_total=nothing, total=nothing)
    fields = read_fields(empty)

    assert fields["total"] == "0"
    assert not fields["items"]


@pytest.mark.parametrize(
    "rows",
    [
        TWO_PAGES,
        (NOTED, PAGE_BREAK, CODE_ROW),
        (LANTERN, PAGE_BREAK, replace(CODE_ROW, name="Wrapping\nand a bow")),
        # Only the totals are on the next page.
        (LANTERN, CODE_ROW, PAGE_BREAK),
    ],
)
def test_table_goes_on_on_the_next_page(rows: tuple[MadeRow | str, ...]) -> None:
    changed = vary(rows=rows)

    assert len(read_fields(changed)["items"]) == 2
    assert not list_warnings(changed)


@pytest.mark.parametrize("printed", ["1/2 {word}", "{page}/3 {word}", "{page}/{count} {word} 7", "{page}/{count} Paid"])
def test_wrong_page_number_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(rows=TWO_PAGES, page_number=printed))


def test_missing_page_number_is_never_complete() -> None:
    assert list_leftovers(vary(page_number="Paid"))


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (262, 58),
        (36, 105),
        (38.4, 118),
        (300, 720),
        (44.4, 700),
    ],
)
def test_text_on_a_later_page_is_a_leftover(left: float, top: float) -> None:
    stray = (2, left, top, "Paid", 8.4)
    changed = vary(rows=TWO_PAGES, extra=(stray,))

    assert "Paid" in " ".join(list_leftovers(changed))


@pytest.mark.parametrize(
    ("left", "top"),
    [
        (38.4, 290),
        (183, 325),
        (300, 345),
        (120, 358),
        (38.4, 400),
        (38.4, 440),
    ],
)
@pytest.mark.parametrize("size", [6, 7.2, 8.4, 9])
def test_text_between_the_parts_is_a_leftover(left: float, top: float, size: float) -> None:
    changed = vary(extra=((1, left, top, "Paid", size),))

    assert "Paid" in " ".join(list_leftovers(changed))


def test_words_with_a_colon_are_usual_in_items() -> None:
    row = replace(LANTERN, name="Lantern: green", note=("Size: 7",))
    changed = vary(rows=(row, CODE_ROW))
    first, _ = read_fields(changed)["items"]

    assert (first["name"], first["note"]) == ("Lantern: green", "Size: 7")
    assert not list_warnings(changed)


def test_text_far_below_a_note_is_a_leftover() -> None:
    stray = (1, 38.4, 470, "Paid", 7.2)

    assert list_leftovers(vary(rows=(NOTED, CODE_ROW), extra=(stray,)))
