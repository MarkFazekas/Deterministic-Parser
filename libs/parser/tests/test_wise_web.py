"""Tests of the schema Invoice / Wise Web with made-up invoices; the samples of the generator are in `cases`."""

from dataclasses import replace

import pytest
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from made_invoices import MadeInvoice, make_invoice
from wise_web import FOREIGN, PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

CHAIR = ("Garden chair", "40", "2", "80")
CUSHION = ("Cushion", "12.5", "1", "12.5")
LONG_TERMS = ("TERMS", *("Pay soon.",) * 20)


def test_plain_invoice_has_no_warning() -> None:
    assert not read_complete(PLAIN).warnings


def test_value_printed_twice_is_read_once() -> None:
    copy = 54.3, 109, "A-17", 10
    answer = read_complete(replace(PLAIN, extra=(copy,)))

    assert answer.data.model_dump()["invoice_number"] == "A-17"
    warning = only(answer.warnings)
    assert (warning.code, warning.character_count) == ("repeated_text", 4)


def test_data_always_has_every_field() -> None:
    changed = replace(PLAIN, top_texts=(), purchase_order=(), terms=(), bank=())

    assert list(read_fields(changed)) == [
        "invoice_number",
        "issue_date",
        "due_date",
        "currency",
        "total",
        "currency_symbol",
        "purchase_order",
        "seller",
        "buyer",
        "items",
        "subtotal",
        "discount",
        "tax_rate",
        "tax",
        "shipping",
        "terms",
        "bank_details",
    ]


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("03/04/2031", "2031-04-03"),
        ("2031-04-03", "2031-04-03"),
        ("03 Apr 2031", "2031-04-03"),
        ("3 Sept 2031", "2031-09-03"),
        ("", None),
    ],
)
def test_date_formats(printed: str, expected: str | None) -> None:
    changed = replace(PLAIN, top_texts=("A-17", printed, ""))

    assert read_fields(changed)["issue_date"] == expected


@pytest.mark.parametrize("printed", ["31/02/2031", "12.04.2031", "03 Abc 2031", "04/2031", "03/04/31"])
def test_unclear_date_is_a_leftover(printed: str) -> None:
    changed = replace(PLAIN, top_texts=("A-17", printed, "11/01/2027"))

    assert list_leftovers(changed) == [printed]


@pytest.mark.parametrize(
    "extra",
    [
        (20, 20, "27/12/2026, 10:15", 8),
        (20, 830, "https://invoice.example/print", 8),
        (54, 830, "Printed by a browser", 8),
        (450, 109, "Draft", 10),
        (450, 163, "Draft", 10),
        (303, 176, "Small print", 6),
        (400, 240, "Between the columns", 10),
    ],
)
def test_foreign_text_is_a_leftover(extra: tuple[float, float, str, float]) -> None:
    _, _, text, _ = extra
    changed = replace(PLAIN, extra=(extra,))

    assert list_leftovers(changed) == [text]


def test_item_over_two_pages() -> None:
    items = (CHAIR, ("with a red",), None, ("cushion",), CUSHION)
    changed = replace(PLAIN, items=items)

    assert read_fields(changed)["items"] == [
        {"description": "Garden chair\nwith a red\ncushion", "unit_cost": "40", "quantity": "2", "amount": "80"},
        {"description": "Cushion", "unit_cost": "12.5", "quantity": "1", "amount": "12.5"},
    ]


@pytest.mark.parametrize(
    ("changed", "leftover"),
    [
        (replace(PLAIN, items=(CHAIR, None, ("in red",), CUSHION)), "in red"),
        (replace(PLAIN, buyer=("Sample Buyer Inc.", None, "Copy")), "Copy"),
        (replace(PLAIN, terms=(*LONG_TERMS, None, "Pay in full.")), "Pay in full."),
        (replace(PLAIN, terms=(*LONG_TERMS, None, "Pay in full."), bank=()), "Pay in full."),
        (replace(PLAIN, bank=("BANK ACCOUNT DETAILS", "Example Bank", None, "Paid")), "Paid"),
    ],
    ids=["description", "buyer", "terms", "last terms", "bank details"],
)
def test_text_on_the_page_after_one_with_room(changed: MadeInvoice, leftover: str) -> None:
    assert list_leftovers(replace(changed, room=40)) == [leftover]
    assert read_complete(replace(changed, room=11))


@pytest.mark.parametrize("baseline", [12, 20, 30])
def test_text_in_the_margin_of_the_next_page(baseline: float) -> None:
    stray = replace(PLAIN, buyer=("Sample Buyer Inc.", None, "Paid"), next_top=baseline)

    assert list_leftovers(stray) == ["Paid"]


def test_unknown_heading_at_the_top_of_a_page() -> None:
    terms = ("NOTES", *LONG_TERMS[1:])
    changed = replace(FOREIGN, terms=terms, bank=(None, *FOREIGN.bank))

    assert read_fields(changed)["bank_details"] == "Example Bank\nAccount number: 000"
    assert "PAY INTO" in list_leftovers(replace(changed, room=200))


def test_item_without_a_description() -> None:
    changed = replace(PLAIN, items=(("", "92.5", "1", "92.5"),))

    assert read_fields(changed)["items"] == [
        {"description": None, "unit_cost": "92.5", "quantity": "1", "amount": "92.5"},
    ]


def test_text_above_the_first_item_is_a_leftover() -> None:
    changed = replace(PLAIN, items=(("Garden",), CHAIR, CUSHION))

    assert list_leftovers(changed) == ["Garden"]


def test_unclear_number_is_a_leftover() -> None:
    changed = replace(PLAIN, items=(("Garden chair", "40", "a pair", "80"), CUSHION))

    assert list_leftovers(changed) == ["a pair"]


def test_number_that_is_longer_than_its_header() -> None:
    price = "123,456,789.25"
    changed = replace(PLAIN, items=(("Yacht", price, "1", price),))

    assert read_fields(changed)["items"] == [
        {"description": "Yacht", "unit_cost": "123456789.25", "quantity": "1", "amount": "123456789.25"},
    ]


def test_long_address_moves_the_table_to_the_next_page() -> None:
    changed = replace(PLAIN, buyer=("Sample Buyer Inc.", None, "1 Example Street"))

    assert read_fields(changed)["buyer"] == "Sample Buyer Inc.\n1 Example Street"


@pytest.mark.parametrize(
    ("changed", "failure"),
    [
        (replace(PLAIN, label_size=10), "SchemaError: The labels above the table cannot be told from the other text"),
        (replace(PLAIN, header=("Description", "Amount")), "SchemaError: The header of the table is missing"),
        (replace(PLAIN, total=("", "")), "SchemaError: The total is missing"),
    ],
    ids=["labels", "header", "total"],
)
def test_missing_part(changed: MadeInvoice, failure: str) -> None:
    assert read_incomplete(changed).failure == failure


def test_text_without_the_grid_is_another_layout() -> None:
    changed = replace(PLAIN, labels=(), top_texts=())

    assert parse_pdf(make_invoice(changed), SHIPPED_LIBRARY) == UnknownLayout()
