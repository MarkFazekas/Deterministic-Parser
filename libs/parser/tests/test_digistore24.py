"""Tests of the schema Invoice / Digistore24 with made-up invoices; the samples are in `cases`."""

from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from digistore24 import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, read_incomplete, vary
from made_sales import PAGE_BREAK, MadeSale, make_sale

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

NET_SUM, TAX, TOTAL = PLAIN.totals
SERVICE_DATE, CONDITIONS, *OTHER_NOTES = PLAIN.notes
LESSON, CLAY = PLAIN.items
DATE_LABEL = "Date of service performance:"
CONDITIONS_LABEL = "You have agreed to the following payment conditions:"
CREDIT_NOTE = "Credit note due to cancellation"
BROKEN_DESCRIPTION = ("Pottery lesson", PAGE_BREAK, "for two people")
BROKEN_LESSON = ("7001", BROKEN_DESCRIPTION, *LESSON[2:])
# The totals in a language that nobody has declared.
FOREIGN_NET_SUM = ("Before tax:", NET_SUM[1])
FOREIGN_TAX = ("Tax Sample Land (10%):", TAX[1])
ZERO = "EUR 0.00"
CREDIT_NOTE_NUMBERS = ("Credit note no.: T-601", "Original invoice no: T-501")
PAYOUT = ("Payout amount:", "EUR 87.56")
CREDIT_NOTE_TOTALS = (("Credit note amount (net):", "EUR 79.60"), TAX, PAYOUT)
TAX_AMOUNT = "EUR 7.96"
DISCOUNT_AMOUNT = "EUR -19.90"
WRONG_ITEM = ("7001", ("Pottery lesson",), "EUR 39.80", "2.1", "EUR 99.50")
NEW_PAGE_NOTE = (2, f"{PAGE_BREAK}More text")
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "kind": "invoice",
        "invoice_number": "T-501",
        "order_number": "ORD-9",
        "customer_number": "CUS-3",
        "issue_date": "2031-05-23",
        "currency": "EUR",
        "seller_name": "Maple Test Lessons",
        "seller_address": "8 Invented Lane\nPlaceholder Town",
        "seller_details": "Maple Test Lessons | 8 Invented Lane\nVAT ID Sample Land: QQ000",
        "buyer": "Sam Placeholder\n31 Pretend Road\nNowhere",
        "items": [
            {
                "product_number": "7001",
                "description": "Pottery lesson\nfor two people",
                "unit_price": "40.00",
                "quantity": "2",
                "total_price": "80.00",
            },
            {
                "product_number": "7002",
                "description": "Clay",
                "unit_price": "6.50",
                "quantity": "3",
                "total_price": "19.50",
            },
        ],
        "discount_code": "TEST-FIVE",
        "discount_rate": "-20",
        "discount": "-19.90",
        "net_sum": "79.60",
        "tax_country": "Sample Land",
        "tax_rate": "10",
        "tax": "7.96",
        "total": "87.56",
        "service_date": "2031-05-24",
        "payment_conditions": "Pay once",
        "notes": "Money is taken from a pretend account.\nNothing here is real.",
    }
)
# What an invoice without an optional part has in its place, and the fields that are empty then.
OPTIONAL_PARTS: Mapping[str, object] = MappingProxyType(
    {
        "buyer": (),
        "day": "",
        "footer": (),
        "notes": (),
        "numbers": ("Invoice no: T-501",),
        "discount": (),
    }
)
EMPTY_FIELDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "buyer": ("buyer",),
        "day": ("issue_date",),
        "footer": ("seller_details",),
        "notes": ("service_date", "payment_conditions", "notes"),
        "numbers": ("order_number", "customer_number"),
        "discount": ("discount_code", "discount_rate", "discount"),
    }
)
COUNTS = range(len(OPTIONAL_PARTS) + 1)
COMBINATIONS = tuple(missing for count in COUNTS for missing in combinations(OPTIONAL_PARTS, count))


def leave_out(names: Collection[str]) -> dict[str, object]:
    """Returns the fields of the plain invoice without some of them."""
    return {name: field for name, field in FIELDS.items() if name not in names}


def with_notes(first: str, second: str, line_count: int) -> MadeSale:
    """Places a second note some lines below the first one."""
    return vary(notes=((4, first), (line_count, second)))


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes = {name: OPTIONAL_PARTS[name] for name in missing}
    empty = [field for name in missing for field in EMPTY_FIELDS[name]]

    assert read_fields(vary(**changes)) == leave_out(empty)


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(seller=(), sender=""), "buyer", FIELDS["buyer"]),
        (vary(discount=("Discount", "", "EUR -19.90")), "discount", "-19.90"),
        (vary(discount=('Discount code "A"B"', "", "EUR -19.90")), "discount_code", 'A"B'),
        (vary(totals=(NET_SUM, ("VAT (10%):", TAX_AMOUNT), TOTAL)), "tax", "7.96"),
        (vary(totals=(NET_SUM, ("VAT Sample (Upper) (10%):", TAX_AMOUNT), TOTAL)), "tax_country", "Sample (Upper)"),
        (vary(day="2031-05-23"), "issue_date", "2031-05-23"),
        (vary(day="23 May 2031"), "issue_date", "2031-05-23"),
        (vary(numbers=("Invoice no: 5", "Order no:", "Customer no: 6")), "customer_number", "6"),
        (vary(notes=((6, "Only a note"),)), "notes", "Only a note"),
        (
            vary(notes=(*PLAIN.notes, NEW_PAGE_NOTE)),
            "notes",
            "Money is taken from a pretend account.\nNothing here is real.\nMore text",
        ),
    ],
)
def test_data_is_returned_as_printed(changed: MadeSale, name: str, expected: object) -> None:
    assert read_fields(changed)[name] == expected


def test_credit_note() -> None:
    changed = vary(title=CREDIT_NOTE, numbers=CREDIT_NOTE_NUMBERS, totals=CREDIT_NOTE_TOTALS)
    fields = read_fields(changed)

    assert not list_warnings(changed)
    assert fields["kind"] == "credit note"
    assert fields["invoice_number"] == "T-601"
    assert fields["original_invoice_number"] == "T-501"


@pytest.mark.parametrize(
    "changed",
    [
        vary(totals=CREDIT_NOTE_TOTALS),
        vary(totals=(NET_SUM, TAX, PAYOUT)),
        vary(title=CREDIT_NOTE, numbers=CREDIT_NOTE_NUMBERS),
    ],
    ids=["invoice", "only the total", "credit note"],
)
def test_title_that_contradicts_the_totals(changed: MadeSale) -> None:
    assert list_warnings(changed) == ["kinds_differ"]


def test_item_that_continues_below_a_repeated_header() -> None:
    assert read_fields(vary(items=(BROKEN_LESSON, CLAY))) == FIELDS


@pytest.mark.parametrize(
    ("changed", "wording"),
    [
        (vary(title="Tax Bill"), "Tax Bill"),
        (vary(header=("Product", "List price", "Quantity", "Total price")), "List price"),
        (vary(numbers=("Invoice number: T-501",)), "Invoice number:"),
    ],
)
def test_unknown_label_at_a_certain_place_is_a_warning(changed: MadeSale, wording: str) -> None:
    warning = only(read_complete(changed).warnings)

    assert (warning.code, warning.text) == ("unknown_label", wording)


def test_unknown_title_does_not_say_which_kind_it_is() -> None:
    assert "kind" not in read_fields(vary(title="Tax Bill"))


def test_totals_in_another_language() -> None:
    changed = vary(totals=(FOREIGN_NET_SUM, FOREIGN_TAX, ("After tax:", TOTAL[1])))

    assert read_fields(changed) == leave_out(("tax_country",))
    assert set(list_warnings(changed)) == {"unknown_label"}


@pytest.mark.parametrize(
    "changed",
    [
        vary(totals=(NET_SUM, TAX, (TOTAL[0], "EUR 88.00"))),
        vary(totals=(NET_SUM, ("VAT (20%):", TAX[1]), TOTAL)),
        vary(discount=("Discount", "-50%", "EUR -19.90")),
        vary(items=(WRONG_ITEM,)),
    ],
    ids=["total", "tax", "discount", "item"],
)
def test_amounts_that_do_not_add_up(changed: MadeSale) -> None:
    assert set(list_warnings(changed)) == {"amounts_do_not_add_up"}


@pytest.mark.parametrize(
    "totals",
    [
        (NET_SUM, ("Handling:", "EUR 5.00"), TAX, TOTAL),
        (*PLAIN.totals, ("Deposit:", "EUR 5.00")),
        (NET_SUM, ("Late fee (10%):", TAX_AMOUNT), TOTAL),
        (NET_SUM, TAX, ("Balance due:", TOTAL[1])),
        (("Total sum:", "EUR 79.60"), TAX, ("Net sum:", "EUR 87.56")),
        (FOREIGN_NET_SUM, FOREIGN_TAX, ("Open:", "EUR 80.00")),
        (("Before tax:", ZERO), ("Tax (10%):", ZERO), ("Open:", ZERO)),
        (NET_SUM, ("VAT:", TAX[1]), TOTAL),
        (NET_SUM, TOTAL),
        (NET_SUM, (TAX[0], "USD 7.96"), TOTAL),
        (("Net sum", NET_SUM[1]), TAX, TOTAL),
    ],
)
def test_totals_that_are_not_certain(totals: tuple[tuple[str, str], ...]) -> None:
    leftovers = " ".join(list_leftovers(vary(totals=totals)))

    assert any(label in leftovers for label, _ in totals)


@pytest.mark.parametrize(
    ("changed", "leftovers"),
    [
        (vary(title="Quantity"), ["Quantity"]),
        (vary(title="Tax Invoice 2"), ["Tax Invoice 2"]),
        (vary(title=CREDIT_NOTE), ["Invoice no: T-501"]),
        (vary(numbers=("Invoice no: 5", "Tax no: 6")), ["Tax no: 6"]),
        (vary(numbers=("Order no: 5", "Order no: 6")), ["Order no: 5"]),
        (vary(numbers=("Invoice no: 5 Order no: 6",)), ["Invoice no: 5 Order no: 6"]),
        (vary(numbers=("Invoice no: 5", "6")), ["6"]),
        (
            vary(numbers=("Invoice no: 5", "Customer no: 1", "Order no: 6")),
            ["Invoice no: 5", "Customer no: 1", "Order no: 6"],
        ),
        (vary(discount=("Shipping", "", DISCOUNT_AMOUNT)), ["Shipping", DISCOUNT_AMOUNT]),
        (vary(discount=('Discount code ""', "", "EUR -19.90")), ['Discount code ""', "EUR -19.90"]),
        (vary(discount=("Discount", "2", "EUR -19.90")), ["2"]),
        (
            vary(sender="Maple Test Lessons \N{BULLET} 9 Invented Lane"),
            [*PLAIN.seller, "Maple Test Lessons • 9 Invented Lane"],
        ),
        (vary(notes=((3, "Far away"),)), ["Far away"]),
        (vary(notes=((4, "A      gap"),)), ["A", "gap"]),
        (with_notes("Note", CONDITIONS_LABEL, 1), ["Note", CONDITIONS_LABEL]),
        (with_notes("Note", DATE_LABEL, 3), ["Note", DATE_LABEL]),
    ],
)
def test_what_is_not_certain_is_a_leftover(changed: MadeSale, leftovers: list[str]) -> None:
    assert list_leftovers(changed) == leftovers


def test_text_after_the_conditions_on_a_new_page() -> None:
    changed = vary(notes=(SERVICE_DATE, CONDITIONS, NEW_PAGE_NOTE))

    assert "payment_conditions" not in read_incomplete(changed).data


@pytest.mark.parametrize(
    ("changed", "failure"),
    [
        (vary(page_number="Page 1/3"), "The number of page 1 is missing"),
        (vary(header=("Product", "Unit price", "Quantity", "")), "The header of the table is missing"),
        (
            vary(header=("Quantity", "Unit price", "Product", "Total price")),
            "The header of the table is not as expected",
        ),
        (vary(totals=()), "The totals are missing"),
    ],
    ids=["page number", "header", "swapped header", "totals"],
)
def test_missing_part(changed: MadeSale, failure: str) -> None:
    assert read_incomplete(changed).failure == f"SchemaError: {failure}"


@pytest.mark.parametrize("missing", ["page_number", "title"])
def test_other_layout(missing: str) -> None:
    pdf = make_sale(vary(**{missing: ""}))

    assert parse_pdf(pdf, SHIPPED_LIBRARY) == UnknownLayout()
