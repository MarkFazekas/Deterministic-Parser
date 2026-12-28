"""Tests of an original of the Wise web generator whose text overlaps and runs off the page.

It can never be a complete parse, so it is not in `cases`. How the letters of two mixed lines are divided among the
leftovers is up to the engine; everything else is written from what the page shows.
"""

from pathlib import Path
from typing import Any

import pytest
from checks import only, parse_as
from deterministic_parser import SHIPPED_LIBRARY, Incomplete

ORIGINAL = Path(__file__).parent / "overlapping" / "wise-web-too-long.pdf"
FIRST_LINE = "Test item {number:02} with a long description that needs to wrap"
SECOND_LINE = "onto a second line in the table of the sample"
TERMS_LINE = "Term line {number:02}: sample text only."


@pytest.fixture(name="partial", scope="module")
def read_original() -> Incomplete:
    return parse_as(Incomplete, ORIGINAL.read_bytes(), SHIPPED_LIBRARY)


@pytest.fixture(name="data", scope="module")
def read_data(partial: Incomplete) -> dict[str, Any]:
    dumped = partial.model_dump(mode="json")
    fields: dict[str, Any] = dumped["data"]
    return fields


def test_schema_is_the_best_match(partial: Incomplete) -> None:
    assert partial.schema_version.name == "wise-web"
    assert partial.failure is None


def test_what_is_clear_is_read(data: dict[str, Any]) -> None:
    clear = data.keys() - {"seller", "items", "terms"}

    assert {name: data[name] for name in clear} == {
        "invoice_number": "INV-2026-0417",
        "issue_date": "2026-12-27",
        "due_date": "2027-01-11",
        "currency": "EUR",
        "total": "104.57",
        "currency_symbol": "€",
        "purchase_order": "PO-88231",
        "buyer": "Northfield Test\nIndustries Inc.\n200 Sample Avenue\nFaketown, NY 00000\nUnited States\n"
        "ap@northfield.example.\ncom",
        "subtotal": "73.60",
        "tax_rate": "8.25",
        "tax": "6.07",
        "shipping": "24.90",
    }


def test_items_have_only_their_own_text(data: dict[str, Any]) -> None:
    first, *others = data["items"]

    # The seller runs into the first line of the first item.
    assert first == {"description": SECOND_LINE, "unit_cost": "1.1", "quantity": "2", "amount": "2.2"}
    assert others == [
        {
            "description": f"{FIRST_LINE.format(number=number)}\n{SECOND_LINE}",
            "unit_cost": f"{number}.1",
            "quantity": "2",
            "amount": f"{2 * number}.2",
        }
        for number in range(2, 9)
    ]


def test_terms_have_no_text_of_the_bank_details(data: dict[str, Any]) -> None:
    terms = data["terms"].split("\n")
    # The label of the bank details is printed between the lines 15 and 16, and the page ends after line 22.
    above = [TERMS_LINE.format(number=number) for number in range(1, 15)]
    below = [TERMS_LINE.format(number=number) for number in range(17, 23)]

    assert terms[:14] == above
    assert set(terms) <= {*above, *below}


def test_unclear_text_is_reported_with_its_place(partial: Incomplete) -> None:
    texts = [leftover.text for leftover in partial.leftovers]
    clear = ["Extra line A", "Extra line B", "Term line 15: sample text only.", "BANK ACCOUNT DETAILS"]

    assert set(clear) <= set(texts)
    assert all(leftover.box for leftover in partial.leftovers)


def test_text_below_the_page_is_a_warning(partial: Incomplete) -> None:
    # The terms from line 23 to 30 have 26 characters each, and the bank details from line 7 to 15 have 24.
    count = 8 * 26 + 9 * 24

    warning = only(partial.warnings)
    assert warning.code == "invisible_text"
    assert warning.character_count == count
