"""Tests of the schema Invoice / ThriveCart with made-up invoices; the samples are in `cases`."""

from io import BytesIO
from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from checks import only, parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete
from made_carts import MadeCart, MadeRow, make_cart
from pypdf import PdfReader, PdfWriter
from thrivecart import PLAIN, break_page, list_leftovers, list_warnings, read_complete, read_fields, vary

if TYPE_CHECKING:
    from collections.abc import Mapping

COURSE, EVENINGS, LATER = PLAIN.rows
SUBTOTAL, TAX, TOTAL = PLAIN.totals
LONG_NUMBER = "0" * 45
LONG_WORD = "Maple" * 11
FIELDS: Mapping[str, Any] = MappingProxyType(
    {
        "invoice_number": "000070001",
        "issue_date": "2031-05-03",
        "currency": "USD",
        "total": "99.00",
        "headline_total": "99.00",
        "seller": "Maple Test Lessons\n8 Invented Lane\nPlaceholder Town",
        "buyer": "Sam Placeholder\n31 Pretend Road\nNowhere\nTestland\n+000000000031",
        "payment_method": "credit card",
        "items": [
            {
                "description": "Clay Course",
                "note": "Paid at once ($75.00)",
                "amount": "80.00",
                "later_payments": [],
            },
            {
                "description": "Clay Evenings",
                "amount": "10.00",
                "later_payments": [
                    {"description": "Monthly payments, starting Tue 3rd Jun '31", "amount": "35.00"},
                ],
            },
        ],
        "subtotal": "90.00",
        "tax_rate": "10",
        "tax": "9.00",
        "support_contact": "help@maple.example",
    }
)
# What to change for each part that can be missing, and the field that is empty then.
WITHOUT: Mapping[str, Mapping[str, object]] = MappingProxyType(
    {
        "issue_date": {"date": ""},
        "seller": {"company": "", "seller": ()},
        "buyer": {"billing": "", "buyer": ()},
        "invoice_number": {"number": ("Invoice",)},
        "payment_method": {"paid": ()},
        "support_contact": {"support": ()},
    }
)
PARTS = tuple(WITHOUT)
# One part, two parts, and all of them.
PAIRS = tuple(combinations(PARTS, 2))
COMBINATIONS = (*combinations(PARTS, 1), *PAIRS, PARTS)


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes: dict[str, object] = {}
    expected = dict(FIELDS)
    for part in missing:
        changes |= WITHOUT[part]
        expected.pop(part)

    assert read_fields(vary(**changes)) == expected


def test_later_payment_is_not_in_the_total() -> None:
    total = EVENINGS.amount
    totals = (("Total:", total),)
    changed = vary(rows=(EVENINGS, LATER), totals=totals, amount=total)

    assert read_fields(changed)["items"] == FIELDS["items"][1:]
    assert not list_warnings(changed)


def test_later_payments_belong_to_the_item_above() -> None:
    changed = vary(rows=(COURSE, LATER, EVENINGS, LATER, LATER))
    items = read_fields(changed)["items"]

    assert [len(item["later_payments"]) for item in items] == [1, 2]


def test_seller_in_the_title_only_is_no_data() -> None:
    pdf = make_cart(vary(company="", seller=()))
    writer = PdfWriter(PdfReader(BytesIO(pdf)))
    writer.add_metadata({"/Title": "Maple Test Lessons", "/Author": "Maple Test Lessons"})
    changed = BytesIO()
    writer.write(changed)

    answer = parse_as(Complete, changed.getvalue(), SHIPPED_LIBRARY)
    assert "seller" in answer.data.model_dump()
    assert "Maple" not in answer.data.model_dump_json()


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(number=("Invoice 000070001-1",)), "invoice_number", "000070001-1"),
        (vary(number=("Invoice", LONG_NUMBER, "123")), "invoice_number", f"{LONG_NUMBER}\n123"),
        (vary(date="December 11th 2030"), "issue_date", "2030-12-11"),
        (vary(date="June 22nd 2030"), "issue_date", "2030-06-22"),
        (vary(date="August 31st 2030"), "issue_date", "2030-08-31"),
        (vary(paid=("Paid via PayPal",)), "payment_method", "PayPal"),
        (vary(paid=("Paid via", LONG_WORD, "Voucher")), "payment_method", f"{LONG_WORD}\nVoucher"),
        (
            vary(support=("Contact support: https://help.maple.example/en/",)),
            "support_contact",
            "https://help.maple.example/en/",
        ),
        (
            vary(support=("Contact support:", "help@" + "maple" * 20, "tree.example")),
            "support_contact",
            f"help@{'maple' * 20}\ntree.example",
        ),
        (vary(buyer=("Sam c/o: Kim",)), "buyer", "Sam c/o: Kim"),
    ],
)
def test_data_is_returned_as_printed(changed: MadeCart, name: str, expected: str) -> None:
    assert read_fields(changed)[name] == expected


def test_long_description_and_note() -> None:
    names = ("A long course about clay, glaze, kilns, tools and everything else that a", "beginner needs")
    notes = (
        "Small print that is about as long as the description above it, and so it has to go on in the line below this",
        "everything else",
    )
    row = MadeRow(names=names, amount="$90.00", notes=notes)
    item = read_fields(vary(rows=(row,)))["items"][0]

    assert item["description"] == "\n".join(names)
    assert item["note"] == "\n".join(notes)


def test_line_that_ends_close_to_its_edge() -> None:
    # The next word would have needed only half a point more than there is.
    names = ("A summer tools winter garden course kiln wheel glaze potter beginner", "colour")
    row = MadeRow(names=names, amount="$90.00")
    item = read_fields(vary(rows=(row,)))["items"][0]

    assert item["description"] == "\n".join(names)


@pytest.mark.parametrize(
    "name",
    [
        "Total Tools Ltd",
        "Total-Tools Ltd",
        "Total & Sons Ltd",
        "Subtotal Books",
        "Invoice Works",
        "Description Lab",
        "invoice@hut.example",
        "Sam, invoice.7@hut.example",
        "Sam Total, 7 Hut Lane",
    ],
)
@pytest.mark.parametrize("field", ["seller", "buyer"])
def test_name_that_starts_like_a_label(field: str, name: str) -> None:
    changed = vary(**{field: (name, "Nowhere")})

    assert read_fields(changed)[field] == f"{name}\nNowhere"
    assert not list_warnings(changed)


@pytest.mark.parametrize("printed", ["\N{POUND SIGN} GBP", "CA$ CAD", "$ CAD"])
def test_currency(printed: str) -> None:
    sign, code = printed.split()
    amount = f"{sign}1,250.00"
    row = MadeRow(names=("Clay",), amount=amount)
    totals = (("Total:", amount),)
    headline = f"Total ({code})"
    changed = vary(headline=headline, amount=amount, rows=(row,), totals=totals)

    assert read_fields(changed)["currency"] == code


@pytest.mark.parametrize("first", [EVENINGS, LATER])
def test_row_at_the_start_of_a_page(first: MadeRow) -> None:
    rows = list(PLAIN.rows)
    place = rows.index(first)
    rows[place] = break_page(first)

    assert read_fields(vary(rows=tuple(rows))) == FIELDS


@pytest.mark.parametrize("name", ["seller", "buyer"])
def test_unknown_label_in_a_free_text_is_a_warning(name: str) -> None:
    changed = vary(**{name: ("Maple", "VAT ID: 5")})
    warning = only(read_complete(changed).warnings)

    assert (warning.code, warning.text) == ("labelled_line_in_text", "VAT ID: 5")


@pytest.mark.parametrize(
    "line", ["Total USD 61", "Invoice No. 7", "Invoice number: 7", "Invoice 7", "Total 7", "Subtotal 90"]
)
def test_usual_word_with_a_value_is_a_warning(line: str) -> None:
    changed = vary(buyer=("Sam", line))

    assert read_fields(changed)["buyer"] == f"Sam\n{line}"
    assert list_warnings(changed) == ["labelled_line_in_text"]


@pytest.mark.parametrize(
    "changed",
    [
        vary(amount="$98.00"),
        vary(rows=(COURSE,)),
        vary(totals=(SUBTOTAL, ("Sales tax (20%):", "$9.00"), TOTAL)),
        vary(totals=(SUBTOTAL, TAX, ("Total:", "$98.00"))),
        vary(totals=(TOTAL,)),
    ],
    ids=["total at the top", "items", "tax", "total", "items without a subtotal"],
)
def test_amounts_that_do_not_add_up(changed: MadeCart) -> None:
    assert set(list_warnings(changed)) == {"amounts_do_not_add_up"}


def test_missing_page() -> None:
    assert list_leftovers(vary(page_number="Page {number} of 9"))
