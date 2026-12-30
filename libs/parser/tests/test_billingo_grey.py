"""Tests of the older design of Invoice / billingo: optional parts and pages. The samples are in `cases`."""

from dataclasses import replace
from typing import Any

import pytest
from billingo_grey import KITE, PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo_grey import CODE_ROW, LEFT, PAGE_BREAK, SERIF

NOTED = replace(KITE, note=("Red", "With a long tail"))
TWO_PAGES = (KITE, PAGE_BREAK, CODE_ROW)
EMPTY = ("", "")
DETAIL_FIELDS = ("issue_date", "supply_date", "due_date", "payment_method")


def test_every_field_is_read() -> None:
    fields = read_fields(PLAIN)

    assert fields.pop("items") == [
        {
            "name": "Paper kite",
            "quantity": "3",
            "unit": "pcs",
            "unit_price": "2717.35",
            "net": "8152.05",
            "vat_rate": "20",
            "gross": "9782.46",
        },
        {
            "name": "Handling",
            "quantity": "1",
            "unit": "pcs",
            "unit_price": "613",
            "net": "613",
            "vat_code": "TRL",
            "gross": "613",
        },
    ]
    assert fields == {
        "title": "INVOICE",
        "kind": "invoice",
        "invoice_number": "KIT-2031-31",
        "issue_date": "2031-02-04",
        "supply_date": "2031-02-03",
        "due_date": "2031-02-18",
        "payment_method": "Bank transfer",
        "seller_name": "Kites Test Ltd",
        "seller_address": "Sample City\n31 Invented Way\n00031",
        "seller_tax_number": "30000031-3-31",
        "seller_registration_number": "31-30-000031",
        "seller_eu_tax_number": "EX30000031",
        "bank_account": "30000031-31000003",
        "iban": "EX33300000313100000300000031",
        "bank_name": "Made-up Bank",
        "swift": "SAMPLE31",
        "buyer_name": "Kim Placeholder",
        "buyer_address": "Test Springs\n9 Made-up Road\n00039",
        "buyer_tax_number": "90000039-3-39",
        "net_total": "8765",
        "vat_rates": [{"rate": "20", "vat": "1630"}, {"name": "TRL", "vat": "0"}],
        "total": "10395",
        "currency": "HUF",
        "currency_symbol": "Ft",
        "comment": "Fly it on a windy day.",
        "stamp": "PAID",
    }
    assert not list_warnings(PLAIN)


def test_serif_design_is_read() -> None:
    assert read_complete(vary(sizes=SERIF)) == read_complete(PLAIN)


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
        ({"buyer": ()}, {"buyer_tax_number"}),
        ({"buyer": (), "buyer_address": ()}, {"buyer_tax_number", "buyer_address"}),
        ({"details": (EMPTY,) * 4}, {"issue_date", "supply_date", "payment_method", "due_date"}),
    ],
)
def test_optional_part_may_be_missing(changes: dict[str, Any], missing: set[str]) -> None:
    changed = vary(**changes)

    fields = read_fields(changed)
    assert read_fields(PLAIN).keys() - fields.keys() == missing
    assert not list_warnings(changed)


@pytest.mark.parametrize("place", range(4))
def test_other_columns_keep_their_places(place: int) -> None:
    details = list(PLAIN.details)
    details[place] = EMPTY
    changed = vary(details=tuple(details))

    missing = read_fields(PLAIN).keys() - read_fields(changed).keys()
    assert missing == {DETAIL_FIELDS[place]}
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


def test_seller_without_numbers_is_read() -> None:
    assert "bank_name" not in read_fields(vary(seller=()))


def test_notes_are_returned() -> None:
    texts = {text.name: text.text for text in read_complete(PLAIN).variable_texts}

    assert texts == {
        "page_numbers": "1/1",
        "legal_note": "Keep this with the kite.",
        "service_note": "Kite Billing printed this.",
    }


@pytest.mark.parametrize("name", ["legal", "service"])
def test_note_with_a_label_is_a_leftover(name: str) -> None:
    note = "DUE DATE: 2031. 02. 03."

    assert list_leftovers(vary(**{name: (note,)})) == [note]


@pytest.mark.parametrize("left", [38.4, 440])
@pytest.mark.parametrize("top", [778, 805])
def test_text_beside_or_below_a_note_is_a_leftover(left: float, top: float) -> None:
    assert list_leftovers(vary(extra=((1, left, top, "Paid", 6),)))


def test_document_without_items_is_read() -> None:
    totals = dict.fromkeys(("net_total", "total"), "0 Ft")
    fields = read_fields(vary(rows=(), rates=(), **totals))

    assert (fields["net_total"], fields["total"]) == ("0", "0")
    assert not fields["items"]


@pytest.mark.parametrize(
    "rows",
    [
        TWO_PAGES,
        (NOTED, PAGE_BREAK, CODE_ROW),
        (KITE, PAGE_BREAK, replace(CODE_ROW, name="Handling\nand post")),
        # Only the totals are on the next page.
        (KITE, CODE_ROW, PAGE_BREAK),
    ],
)
def test_table_goes_on_on_the_next_page(rows: tuple[Any, ...]) -> None:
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
        (262, 50),
        (36, 85),
        (38.4, 95),
        (300, 720),
        (38.4, 700),
    ],
)
def test_text_on_a_later_page_is_a_leftover(left: float, top: float) -> None:
    stray = (2, left, top, "Paid", 9)
    changed = vary(rows=TWO_PAGES, extra=(stray,))

    assert "Paid" in " ".join(list_leftovers(changed))


def test_words_with_a_colon_are_usual_in_items() -> None:
    row = replace(KITE, name="Kite: red", note=("Size: 7",))
    changed = vary(rows=(row, CODE_ROW))
    first, _ = read_fields(changed)["items"]

    assert (first["name"], first["note"]) == ("Kite: red", "Size: 7")
    assert not list_warnings(changed)


def test_text_far_below_a_note_is_a_leftover() -> None:
    stray = (1, LEFT, 500, "Paid", 7.2)

    assert list_leftovers(vary(rows=(NOTED, CODE_ROW), extra=(stray,)))
