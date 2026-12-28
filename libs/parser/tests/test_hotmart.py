"""Tests of the schema Invoice / Hotmart with made-up invoices; the samples are in `cases`."""

from dataclasses import replace
from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from hotmart import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, read_incomplete, vary
from made_course_invoices import PAGE_BREAK, CourseInvoice, make_invoice

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_course_invoices import MadeItem

LESSON, CLAY = PLAIN.items
NUMBER, *OTHER_NUMBERS = PLAIN.numbers
SUBTOTAL, TAX, FEE, TOTAL = PLAIN.totals
NOTE, HELP = PLAIN.small
TAX_WITHOUT_NOTE = ("VAT Total  (10.00%)", "EUR 9.95")
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "invoice_number": "T-501",
        "transaction_number": "TR-9",
        "statement_descriptor": "MAPLE LESSONS",
        "purchase_date": "2031-05-23",
        "issue_date": "2031-05-24",
        "currency": "EUR",
        "currency_symbol": "EUR",
        "seller": "Maple Test Lessons\n8 Invented Lane\nPlaceholder Town",
        "seller_vat_number": "QQ0011",
        "buyer": "Sam Placeholder\n31 Pretend Road\nNowhere",
        "buyer_email": "sam@example.com",
        "buyer_vat_number": "QQ 123456",
        "items": [
            {
                "number": 1,
                "description": "Pottery lesson\nOnline",
                "quantity": "2",
                "unit_price": "40.00",
                "total": "80.00",
            },
            {"number": 2, "description": "Clay", "quantity": "3", "unit_price": "6.50", "total": "19.50"},
        ],
        "subtotal": "99.50",
        "tax_rate": "10.00",
        "tax": "9.95",
        "installment_fee": "1.25",
        "total": "110.70",
        "help_center": "help.maple.example.com",
        "tax_note": "Pretend tax",
    }
)
TOTALS_WITHOUT_NOTE = (SUBTOTAL, TAX_WITHOUT_NOTE, FEE, TOTAL)
# What an invoice without an optional part has in its place, and the fields that are empty then.
OPTIONAL_PARTS: Mapping[str, object] = MappingProxyType(
    {
        "seller": (),
        "buyer": (),
        "numbers": (NUMBER, *OTHER_NUMBERS[2:]),
        # Without the note, the text below it moves up.
        "small": ((41.25, HELP[1]),),
    }
)
EMPTY_FIELDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "seller": ("seller", "seller_vat_number"),
        "buyer": ("buyer", "buyer_email", "buyer_vat_number"),
        "numbers": ("transaction_number", "statement_descriptor"),
        "small": ("tax_note",),
    }
)
COUNTS = range(len(OPTIONAL_PARTS) + 1)
COMBINATIONS = tuple(missing for count in COUNTS for missing in combinations(OPTIONAL_PARTS, count))
# In a language that nobody has declared.
FOREIGN = vary(
    title="Slip",
    numbers=(
        ("Serial", "T-501"),
        ("Booking", "TR-9"),
        ("Shown as", "MAPLE LESSONS"),
        ("Bought", "23/05/2031"),
        ("Written", "24/05/2031"),
    ),
    buyer_label="For",
    buyer=("Sam Placeholder",),
    seller=("Maple Test Lessons",),
    header=("#", "Thing", "Count", "Each", "Together"),
    totals=(
        ("Without levy", SUBTOTAL[1]),
        ("Levy  (10.00%) *", "EUR 9.95"),
        ("Splitting", FEE[1]),
        ("Settled", TOTAL[1]),
    ),
    small=(NOTE, (21.75, "Unsure? help.maple.example.com")),
)
# What older invoices print beside the fee.
OLDER_FEE = "Interest Total"
ZERO = "EUR 0.00"
FOREIGN_ZEROS = tuple((label, ZERO) for label, _ in FOREIGN.totals)
# Every line that can start a page: four items, the totals and the small print.
SMALL_PRINT = (NOTE[1], HELP[1])
TOTAL_LABELS = ("Subtotal", "VAT Total  (0.00%) *", "Installment fee", "Amount is paid in full")
ROWS = ("1", "2", "3", "4", *TOTAL_LABELS, *SMALL_PRINT)
ITEM_COUNT = 4
FREE_ITEM = (("Clay", "Online"), "1", ZERO, ZERO)


def leave_out(*names: str) -> dict[str, object]:
    """Returns the fields of the plain invoice without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def break_before(place: int) -> CourseInvoice:
    """Makes an invoice in which one line starts a new page."""
    rows = list(ROWS)
    rows[place] = f"{PAGE_BREAK}{rows[place]}"
    numbers = rows[:ITEM_COUNT]
    *labels, note, question = rows[ITEM_COUNT:]
    return vary(
        items=tuple((number, *FREE_ITEM) for number in numbers),
        totals=tuple((label, ZERO) for label in labels),
        small=((41.25, note), (21.75, question)),
    )


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes = {name: OPTIONAL_PARTS[name] for name in missing}
    if "small" in missing:
        changes["totals"] = TOTALS_WITHOUT_NOTE
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(vary(**changes)) == leave_out(*empty)


def test_no_small_print() -> None:
    changed = vary(small=(), totals=TOTALS_WITHOUT_NOTE)

    assert read_fields(changed) == leave_out("tax_note", "help_center")


def test_only_a_note() -> None:
    assert read_fields(vary(small=(NOTE,))) == leave_out("help_center")


@pytest.mark.parametrize("scale", [0.4, 0.8])
def test_scale_changes_no_data(scale: float) -> None:
    assert read_fields(vary(scale=scale)) == FIELDS


@pytest.mark.parametrize("repeats_header", [True, False])
@pytest.mark.parametrize("place", range(len(ROWS)))
def test_every_row_can_start_a_page(place: int, *, repeats_header: bool) -> None:
    changed = replace(break_before(place), repeats_header=repeats_header)
    if place < ITEM_COUNT and not repeats_header:
        # The layout always prints the header above items.
        assert "Clay" in list_leftovers(changed)
        return
    fields = read_fields(changed)

    items = fields["items"]
    assert isinstance(items, list)
    assert [item["number"] for item in items] == [1, 2, 3, 4]
    assert (fields["tax_note"], fields["help_center"]) == ("Pretend tax", "help.maple.example.com")


def test_description_that_continues_on_the_next_page() -> None:
    description = ("Pottery lesson", f"{PAGE_BREAK}Online")
    item: MadeItem = ("1", description, *LESSON[2:])

    assert read_fields(vary(items=(item, CLAY))) == FIELDS


def test_empty_invoice_number() -> None:
    numbers = (NUMBER[:1], *OTHER_NUMBERS)

    assert read_fields(vary(numbers=numbers)) == leave_out("invoice_number")


def test_sign_of_the_euro_without_a_width() -> None:
    price = "€ 64.90"
    totals = (
        ("Subtotal", price),
        ("VAT Total  (10.00%)", "€ 6.49"),
        (OLDER_FEE, "€ 0.00"),
        (TOTAL[0], "€ 71.39"),
    )
    item: MadeItem = ("1", ("Clay",), "1", price, price)
    fields = read_fields(vary(items=(item,), totals=totals, small=()))

    assert (fields["currency"], fields["total"]) == ("EUR", "71.39")
    assert fields["currency_symbol"] == "€"


@pytest.mark.parametrize("wording", ["Service", "Thing"])
def test_unknown_label_at_a_certain_place_is_a_warning(wording: str) -> None:
    changed = vary(header=("#", wording, "Quantity", "Unit Price", "Total"))
    warning = only(read_complete(changed).warnings)

    assert (warning.code, warning.text) == ("unknown_label", wording)


def test_another_language() -> None:
    assert read_fields(FOREIGN) == leave_out(
        "seller", "seller_vat_number", "buyer", "buyer_email", "buyer_vat_number"
    ) | {
        "seller": "Maple Test Lessons",
        "buyer": "Sam Placeholder",
    }
    assert set(list_warnings(FOREIGN)) == {"unknown_label"}


@pytest.mark.parametrize(
    "changes",
    [
        {"title": PLAIN.title},
        {"buyer_label": PLAIN.buyer_label},
        {"numbers": PLAIN.numbers},
        {"header": PLAIN.header},
        {"totals": PLAIN.totals},
        {"small": PLAIN.small},
        {"seller": PLAIN.seller},
        {"buyer": PLAIN.buyer},
    ],
    ids=lambda changes: next(iter(changes)),
)
def test_one_known_label_makes_the_language_known(changes: dict[str, object]) -> None:
    assert read_incomplete(replace(FOREIGN, **changes))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "changes",
    [
        {"numbers": FOREIGN.numbers[:4]},
        {"totals": (*FOREIGN.totals[:3], ("Still open", "EUR 80.00"))},
        {"items": (), "totals": FOREIGN_ZEROS},
    ],
    ids=["missing row", "wrong sum", "nothing to add"],
)
def test_places_that_tell_nothing_in_another_language(changes: dict[str, object]) -> None:
    assert read_incomplete(replace(FOREIGN, **changes))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "changed",
    [
        vary(totals=(SUBTOTAL, TAX, FEE, (TOTAL[0], "EUR 120.70"))),
        vary(totals=(SUBTOTAL, ("VAT Total  (20.00%) *", "EUR 9.95"), FEE, TOTAL)),
        vary(items=(("1", ("Clay",), "2", "EUR 39.00", "EUR 80.00"), CLAY)),
    ],
    ids=["last row", "rate", "item"],
)
def test_amounts_that_do_not_add_up(changed: CourseInvoice) -> None:
    assert set(list_warnings(changed)) == {"amounts_do_not_add_up"}


@pytest.mark.parametrize(
    "totals",
    [
        (SUBTOTAL, ("Handling", "EUR 5.00"), TAX, FEE, TOTAL),
        (*PLAIN.totals, ("Deposit", "EUR 5.00")),
        (SUBTOTAL, TAX, ("Late fee", FEE[1]), TOTAL),
        (SUBTOTAL, TAX, FEE, ("Balance due", TOTAL[1])),
        (("Installment fee", SUBTOTAL[1]), TAX, ("Subtotal", FEE[1]), TOTAL),
        FOREIGN.totals,
        (SUBTOTAL, ("VAT Total", "EUR 9.95"), FEE, TOTAL),
        (SUBTOTAL, TAX, TOTAL),
        (SUBTOTAL, (TAX[0], "USD 9.95"), FEE, TOTAL),
    ],
)
def test_totals_that_are_not_certain(totals: tuple[tuple[str, str], ...]) -> None:
    leftovers = " ".join(list_leftovers(vary(totals=totals)))
    # A gap of two spaces is one in the leftovers.
    labels = [label.replace("  ", " ") for label, _ in totals]

    assert any(label in leftovers for label in labels)


@pytest.mark.parametrize(
    ("changed", "failure"),
    [
        (vary(header=("#", "Item", "Quantity", "Unit Price", "")), "The header of the table is missing"),
        (vary(header=("#", "Work", "Hours", "Rate", "Sum")), "The header of the table is not as expected"),
        (vary(buyer_label="", buyer=(), seller=()), "The label of the buyer is missing"),
        (vary(totals=()), "The totals are missing"),
    ],
    ids=["header", "other header", "buyer", "totals"],
)
def test_missing_part(changed: CourseInvoice, failure: str) -> None:
    assert read_incomplete(changed).failure == f"SchemaError: {failure}"


@pytest.mark.parametrize("missing", ["title", "numbers"])
def test_other_layout(missing: str) -> None:
    pdf = make_invoice(vary(**{missing: ""}))

    assert parse_pdf(pdf, SHIPPED_LIBRARY) == UnknownLayout()
