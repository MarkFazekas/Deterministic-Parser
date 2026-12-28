"""Tests of the schema Invoice / Shift Network with made-up invoices; the samples are in `cases`."""

from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from made_orders import PAGE_BREAK, MadeOrder, make_order
from shift_network import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, read_incomplete, vary

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

_, DISCOUNT = PLAIN.items
# A line of a description that has no space for another word.
FULL_LINE = "Pottery lesson with a kiln, a wheel, some clay and tools for new hands"
ACCESS, OFFERS, EMAIL, PHONE = PLAIN.closing
ITEMS = (
    {
        "quantity": "2",
        "description": "POT-1 - $40.00 - Pottery lesson\nfor two people",
        "unit_price": "40.00",
        "total": "80.00",
    },
    {"quantity": "1", "description": "TEST-FIVE - -$5.00", "unit_price": "-5.00", "total": "-5.00"},
)
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "invoice_number": "70311",
        "issue_date": "2031-05-06",
        "due_date": "2031-05-06",
        "total": "75.00",
        "currency_symbol": "$",
        "seller": "Maple Test Lessons\n8 Invented Lane\nPlaceholder Town",
        "buyer": "Sam Placeholder\n31 Pretend Road\nNowhere",
        "items": list(ITEMS),
        "payments": [{"payment_date": "2031-05-06", "description": "Card - Approved", "amount": "50.00"}],
        "total_payments": "50.00",
        "payments_due": [{"due_date": "2031-06-07", "status": "Current", "amount": "25.00"}],
        "outstanding_balance": "25.00",
        "balance_due": "25.00",
        "access_url": "https://maple.example.com/in",
        "offers_url": "https://maple.example.com/all",
        "contact_email": "ask@maple.example.com",
        "contact_phone": "+00 0000 0000",
    }
)
CLOSING_FIELDS = ("access_url", "offers_url", "contact_email", "contact_phone")
# What an invoice without an optional part has in its place, and the fields that are empty then.
OPTIONAL_PARTS: Mapping[str, object] = MappingProxyType(
    {"day": "", "number": ("",), "due_day": "", "buyer": (), "closing": ()}
)
EMPTY_FIELDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "day": ("issue_date",),
        "number": ("invoice_number",),
        "due_day": ("due_date",),
        "buyer": ("buyer",),
        "closing": CLOSING_FIELDS,
    }
)
COUNTS = range(len(OPTIONAL_PARTS) + 1)
COMBINATIONS = tuple(missing for count in COUNTS for missing in combinations(OPTIONAL_PARTS, count))
# Labels that nobody has declared, as in another language.
FOREIGN: Mapping[str, object] = MappingProxyType(
    {
        "title": "Bill",
        "box_labels": ("Issued", "Ref.", "Pay by"),
        "buyer_label": "For:",
        "header": ("Count", "Text", "Each", "Sum"),
        "total": ("Everything", "$75.00"),
        "payments_heading": "Received",
        "total_payments": ("All received", "$50.00"),
        "dues_heading": "Open",
        "balances": (("Rest", "$25.00"), ("Now", "$25.00")),
    }
)
FOREIGN_ORDER = vary(**FOREIGN, closing=())


def leave_out(names: Collection[str]) -> dict[str, object]:
    """Returns the fields of the plain invoice without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


# Every row, heading and paragraph below the first header, by its place.
AMOUNT = "$1.00"
CASH = ("5/6/2031", ("Cash",), AMOUNT)
CURRENT = ("6/7/2031", ("Current",), AMOUNT)
ROWS: tuple[tuple[object, ...], ...] = (
    ("1", ("Clay",), AMOUNT, AMOUNT),
    ("1", ("Glaze",), AMOUNT, AMOUNT),
    ("Total Purchases", "$2.00"),
    ("Payments Made",),
    CASH,
    ("Total Payments & Adjustments", AMOUNT),
    ("Payments Due",),
    CURRENT,
    ("Outstanding Balance", AMOUNT),
    ("Balance Due Now", AMOUNT),
    *((line, space) for space, line in PLAIN.closing),
)


def make_long(broken: int | None) -> MadeOrder:
    """Makes an invoice in which one of the rows starts a new page."""
    rows = list(ROWS)
    if broken is not None:
        first, *others = rows[broken]
        rows[broken] = (f"{PAGE_BREAK}{first}", *others)
    closing = [(space, line) for line, space in rows[10:]]
    return vary(
        items=tuple(rows[:2]),
        total=rows[2],
        payments_heading=rows[3][0],
        payments=(rows[4],),
        total_payments=rows[5],
        dues_heading=rows[6][0],
        dues=(rows[7],),
        balances=tuple(rows[8:10]),
        closing=tuple(closing),
    )


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes = {name: OPTIONAL_PARTS[name] for name in missing}
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(vary(**changes)) == leave_out(empty)


@pytest.mark.parametrize("missing", range(4))
def test_paragraph_that_is_missing(missing: int) -> None:
    lines = [line for _, line in PLAIN.closing]
    lines.pop(missing)
    spaces = (ACCESS[0], 21, 21)
    changed = vary(closing=tuple(zip(spaces, lines, strict=True)))

    assert read_fields(changed) == leave_out((CLOSING_FIELDS[missing],))


@pytest.mark.parametrize("broken", range(len(ROWS)))
def test_every_line_can_start_a_page(broken: int) -> None:
    order = make_long(broken)

    assert read_fields(order) == read_fields(make_long(None))
    assert not list_warnings(order)


def test_item_that_continues_below_a_repeated_header() -> None:
    # They fill the first page.
    lines = (FULL_LINE,) * 47
    broken = ("2", (*lines, f"{PAGE_BREAK}for two people"), "$40.00", "$80.00")
    answer = read_complete(vary(items=(broken, DISCOUNT)))
    row = answer.data.model_dump()["items"][0]

    assert row["description"] == "\n".join((*lines, "for two people"))


def test_item_does_not_continue_after_a_page_with_room() -> None:
    broken = ("2", (FULL_LINE, f"{PAGE_BREAK}for two people"), "$40.00", "$80.00")

    assert list_leftovers(vary(items=(broken, DISCOUNT))) == ["for two people"]


def test_address_does_not_continue_after_room() -> None:
    long_line = f"{OFFERS[1]}/ww"
    rest = "w" * 9

    assert read_complete(vary(closing=((43.66, long_line), (11.25, rest))))
    broken = ((43.66, long_line), (0, f"{PAGE_BREAK}{rest}"))
    assert rest in list_leftovers(vary(closing=broken))


def test_two_payments_due() -> None:
    dues = (("6/7/2031", ("Current",), "$20.00"), ("", ("Later",), "$5.00"))
    changed = vary(dues=dues)

    assert not list_warnings(changed)
    assert read_fields(changed)["payments_due"] == [
        {"due_date": "2031-06-07", "status": "Current", "amount": "20.00"},
        {"status": "Later", "amount": "5.00"},
    ]


def test_unknown_wording_that_changes_nothing() -> None:
    changed = vary(header=("Hours", "Description", "Unit Price", "Total"))
    warning = only(read_complete(changed).warnings[:1])

    assert (warning.code, warning.text) == ("unknown_label", "Hours")


def test_document_in_another_language() -> None:
    assert read_fields(FOREIGN_ORDER) == leave_out(CLOSING_FIELDS)
    assert set(list_warnings(FOREIGN_ORDER)) == {"unknown_label"}


@pytest.mark.parametrize("name", FOREIGN)
def test_unknown_label_beside_known_ones(name: str) -> None:
    assert read_incomplete(vary(**{name: FOREIGN[name]})).leftovers


@pytest.mark.parametrize(
    "changes",
    [
        {"total": ("Everything", "$80.00")},
        {"balances": (("Rest", "$25.00"), ("Now", "$20.00"))},
        {"closing": PLAIN.closing},
        {"closing": ((ACCESS[0], "Fax: 5"),)},
    ],
    ids=["sum", "balances", "known label", "closing"],
)
def test_other_language_that_is_not_certain(changes: dict[str, object]) -> None:
    assert read_incomplete(vary(**{**FOREIGN, "closing": (), **changes})).leftovers


@pytest.mark.parametrize(
    "changed",
    [
        vary(total=("Total Purchases", "$80.00")),
        vary(items=(("2", ("Clay",), "$40.00", "$75.00"),)),
        vary(payments=(("5/6/2031", ("Cash",), "$51.00"),)),
        vary(dues=(("6/7/2031", ("Current",), "$26.00"),)),
        vary(total_payments=("Total Payments & Adjustments", "$51.00")),
        vary(balances=(PLAIN.balances[0], ("Balance Due Now", "$2,500.00"))),
        vary(balances=(PLAIN.balances[0], ("Balance Due Now", "-$25.00"))),
    ],
    ids=["total", "item", "payment", "due", "total of the payments", "larger balance", "negative balance"],
)
def test_amounts_that_do_not_add_up(changed: MadeOrder) -> None:
    assert set(list_warnings(changed)) == {"amounts_do_not_add_up"}


def test_lines_that_a_browser_adds() -> None:
    header = ((18, 14, "5/6/31, 9:15 PM", 8), (300, 14, "Order", 8))
    footer = ((18, 820, "https://maple.example.com/order", 8), (560, 820, "1/1", 8))
    answer = read_complete(vary(extra=(*header, *footer)))

    assert answer.data == read_complete(PLAIN).data
    assert [text.name for text in answer.variable_texts] == ["browser_header", "browser_footer"]


def test_balance_due_that_is_a_part() -> None:
    changed = vary(balances=(PLAIN.balances[0], ("Balance Due Now", "$20.00")))

    assert not list_warnings(changed)


def test_other_layout() -> None:
    assert parse_pdf(make_order(vary(title="")), SHIPPED_LIBRARY) == UnknownLayout()


@pytest.mark.parametrize(
    ("changed", "failure"),
    [
        (vary(total=("Total Purchases", "$75")), "The total is not as expected"),
        (vary(balances=PLAIN.balances[:1], dues=()), "The totals of the payments are not as expected"),
        (vary(header=("Qty", "Total", "Unit Price", "Description")), "The header of the table is not as expected"),
        (vary(dues_heading="", balances=(), dues=()), "The document has 2 tables instead of 3"),
    ],
    ids=["total", "balance", "swapped header", "table"],
)
def test_missing_part(changed: MadeOrder, failure: str) -> None:
    assert read_incomplete(changed).failure == f"SchemaError: {failure}"


def test_paragraph_with_an_unknown_label() -> None:
    changed = vary(closing=(ACCESS, (21, "Fax: 5"), EMAIL, PHONE))

    assert "Fax: 5" in list_leftovers(changed)
