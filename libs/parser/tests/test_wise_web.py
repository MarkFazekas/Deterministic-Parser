"""Tests of the schema Invoice / Wise Web with made-up invoices; the samples of the generator are in `cases`."""

from dataclasses import replace

import pytest
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from made_invoices import MadeInvoice, make_invoice
from wise_web import PLAIN, list_leftovers, read_complete, read_fields, read_incomplete

LONG_TERMS = tuple(f"{number}. Sample terms." for number in range(1, 21))
CHAIR = ("Garden chair", "40", "2", "80")
CUSHION = ("Cushion", "12.5", "1", "12.5")


def test_plain_invoice_has_no_warning() -> None:
    assert not read_complete(PLAIN).warnings


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("03/04/2026", "2026-04-03"),
        ("2026-04-03", "2026-04-03"),
        ("03 Apr 2026", "2026-04-03"),
        ("3 Sept 2026", "2026-09-03"),
        ("", None),
    ],
)
def test_date_formats(printed: str, expected: str | None) -> None:
    changed = replace(PLAIN, top_texts=("A-17", printed, ""))

    assert read_fields(changed)["issue_date"] == expected


@pytest.mark.parametrize("printed", ["31/02/2026", "12.04.2026", "03 Abc 2026", "04/2026", "03/04/26"])
def test_unclear_date_is_a_leftover(printed: str) -> None:
    changed = replace(PLAIN, top_texts=("A-17", printed, "11/01/2027"))

    assert list_leftovers(changed) == [printed]


@pytest.mark.parametrize("label", ["BANK ACCOUNT DETAILS", "PAY INTO"])
@pytest.mark.parametrize(
    "terms",
    [LONG_TERMS, (*LONG_TERMS, None, "Last line"), ("Short terms",)],
    ids=["below the total", "on the next page", "beside the totals"],
)
def test_bank_details_end_the_terms(label: str, terms: tuple[str | None, ...]) -> None:
    bank = (label, "Example Bank", "00")
    changed = replace(PLAIN, terms=("TERMS", *terms), bank=bank)
    fields = read_fields(changed)

    assert fields["terms"] == "\n".join(filter(None, terms))
    assert fields["bank_details"] == "Example Bank\n00"


@pytest.mark.parametrize("label", ["BANK ACCOUNT DETAILS", "PAY INTO"])
def test_bank_details_without_terms(label: str) -> None:
    changed = replace(PLAIN, terms=(), bank=(label, "Example Bank"))
    fields = read_fields(changed)

    assert fields["terms"] is None
    assert fields["bank_details"] == "Example Bank"


def test_terms_without_bank_details() -> None:
    changed = replace(PLAIN, terms=("TERMS", *LONG_TERMS), bank=())

    assert read_fields(changed)["terms"] == "\n".join(LONG_TERMS)


def test_text_far_below_the_terms_is_a_leftover() -> None:
    changed = replace(PLAIN, terms=("TERMS", *LONG_TERMS), bank=("Thank you",))

    assert list_leftovers(changed) == ["Thank you"]


@pytest.mark.parametrize("baseline", [385, 490], ids=["beside the totals", "below the total"])
def test_text_where_terms_are_missing_is_a_leftover(baseline: float) -> None:
    extra = (54, baseline, "Thank you", 10)
    changed = replace(PLAIN, terms=(), extra=(extra,))

    assert list_leftovers(changed) == ["Thank you"]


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
