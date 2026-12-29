"""Tests of the schema Invoice / WooCommerce with made-up invoices; the samples are in `cases`."""

from dataclasses import replace
from decimal import Decimal
from itertools import combinations
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from checks import only
from made_shops import MadeItem, MadeShop
from woocommerce import (
    PLAIN,
    drop_detail,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    with_amounts,
    with_item,
    with_items,
    with_value,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

EURO = "\N{EURO SIGN}"
FIELDS: Mapping[str, Any] = MappingProxyType(
    {
        "invoice_number": "MT70031",
        "issue_date": "2031-05-03",
        "currency": "EUR",
        "currency_symbol": EURO,
        "total": "1290.50",
        "subtotal": "1290.50",
        "seller": "Maple Test Pottery\n8 Invented Lane\nPlaceholder Town",
        "buyer": "Sam Placeholder\n31 Pretend Road\nTestland\nsam@hut.example",
        "buyer_tax_number": "EX000000031",
        "order_number": "7031",
        "order_date": "2031-05-02",
        "payment_method": "Bank transfer",
        "items": [
            {"description": "Clay Jug", "quantity": "2", "amount": "80.50"},
            {"description": "Clay Cup", "quantity": "1", "amount": "1210.00"},
        ],
        "footer": "Good to know\nThe shop is closed in May.",
    }
)
# The fields that are empty without a part.
WITHOUT: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "seller": ("seller",),
        "buyer": ("buyer", "buyer_tax_number"),
        "details": ("invoice_number", "issue_date", "order_number", "order_date", "payment_method"),
        "footer": ("footer",),
    }
)
PARTS = tuple(WITHOUT)
PAIRS = tuple(combinations(PARTS, 2))
COMBINATIONS = (*combinations(PARTS, 1), *PAIRS, PARTS)
# What can be missing above the table, which moves it.
NO_COLUMNS = ((), ("buyer",), ("details",), ("buyer", "details"))
LONG_CODE = "EX" + "0" * 30
WITH_LONG_CODE = vary(buyer=("Sam", "Tax Number:", LONG_CODE, "0007", "Testland"))
# As many items as move each part to the next page: a row, the totals, and the footer.
FIRST_BREAKS = range(16, 23)
SECOND_BREAKS = range(44, 51)
ITEM_COUNTS = (0, *FIRST_BREAKS, *SECOND_BREAKS)


def test_plain_invoice() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes: dict[str, tuple[str, ...]] = dict.fromkeys(missing, ())
    expected = dict(FIELDS)
    for part in missing:
        for name in WITHOUT[part]:
            expected.pop(name)

    assert read_fields(vary(**changes)) == expected


@pytest.mark.parametrize("place", range(5))
def test_each_detail_can_be_missing(place: int) -> None:
    expected = dict(FIELDS)
    expected.pop(WITHOUT["details"][place])

    assert read_fields(drop_detail(PLAIN, place)) == expected


@pytest.mark.parametrize("count", ITEM_COUNTS)
def test_page_break_at_every_place(count: int) -> None:
    names = [f"Clay {number}" for number in range(count)]
    item = MadeItem(names=("Clay",), quantity="3", amount=f"2.05 {EURO}")
    items = [replace(item, names=(name,)) for name in names]
    total = count * Decimal("2.05")
    shop = with_items(tuple(items), f"{total:.2f} {EURO}")

    answer = read_complete(shop)
    fields = answer.data.model_dump()
    assert [item["description"] for item in fields["items"]] == names
    assert fields["footer"] == FIELDS["footer"]
    assert not answer.warnings


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (with_value(0, "INV-2031/070"), "invoice_number", "INV-2031/070"),
        (with_value(0, "MT0000000000000000", "00007"), "invoice_number", "MT0000000000000000\n00007"),
        (with_value(2, "#7031"), "order_number", "#7031"),
        (with_value(1, "December 11, 2030"), "issue_date", "2030-12-11"),
        # spell-checker:disable-next-line -- the month is in Italian
        (with_value(1, "marzo 9, 2031"), "issue_date", "2031-03-09"),
        (with_value(4, "Credit card (Maple Pay)", "& others"), "payment_method", "Credit card (Maple Pay)\n& others"),
        (vary(logo_height=60), "seller", FIELDS["seller"]),
        (WITH_LONG_CODE, "buyer", "Sam\nTestland"),
        (WITH_LONG_CODE, "buyer_tax_number", f"{LONG_CODE}\n0007"),
        (vary(buyer=("Total Tools Ltd", "Nowhere")), "buyer", "Total Tools Ltd\nNowhere"),
        (vary(footer=("One", "Two", "Three", "Four", "Five", "Six")), "footer", "One\nTwo\nThree\nFour\nFive\nSix"),
    ],
)
def test_data_is_returned_as_printed(changed: MadeShop, name: str, expected: str) -> None:
    assert read_fields(changed)[name] == expected


@pytest.mark.parametrize(
    ("printed", "amount", "currency"),
    [
        ("12700 Ft", "12700", "HUF"),
        ("1270000 Ft", "1270000", "HUF"),
        ("127.50 Ft", "127.50", "HUF"),
        ("7.125 KWD", "7.125", "KWD"),
        ("0.00 CHF", "0.00", "CHF"),
        ("12700 \N{YEN SIGN}", "12700", None),
        ("127.50 $", "127.50", None),
    ],
)
def test_amounts(printed: str, amount: str, currency: str | None) -> None:
    fields = read_fields(with_amounts(printed))

    assert fields["total"] == fields["subtotal"] == amount
    assert only(fields["items"])["amount"] == amount
    assert fields.get("currency") == currency


@pytest.mark.parametrize("quantity", ["1", "1000", "2.5", "0.25", "1.0000"])
def test_quantities(quantity: str) -> None:
    fields = read_fields(with_item("Clay", quantity=quantity))

    assert only(fields["items"])["quantity"] == quantity


@pytest.mark.parametrize("missing", NO_COLUMNS, ids=" ".join)
def test_no_items(missing: tuple[str, ...]) -> None:
    empty = with_items((), f"0.00 {EURO}")
    changes: dict[str, tuple[str, ...]] = dict.fromkeys(missing, ())

    assert read_fields(vary(empty, **changes))["items"] == []


def test_shared_sign_is_a_warning() -> None:
    warning = only(read_complete(with_amounts("127.50 $")).warnings)

    assert warning.code == "ambiguous_currency"


def test_description_over_two_lines() -> None:
    names = ("A tall clay vase for dried grasses, turned by hand and glazed twice in", "dark green, with a lid")
    fields = read_fields(with_item(*names))

    assert only(fields["items"])["description"] == "\n".join(names)


@pytest.mark.parametrize(
    ("name", "lines", "doubtful"),
    [
        ("seller", ("Maple", "VAT ID: 5"), "VAT ID: 5"),
        ("buyer", ("Sam", "Fax: 23"), "Fax: 23"),
        ("footer", ("IBAN: EX05",), "IBAN: EX05"),
    ],
)
def test_unknown_label_in_a_free_text_is_a_warning(name: str, lines: tuple[str, ...], doubtful: str) -> None:
    changed = vary(**{name: lines})

    assert list_warnings(changed) == [("labelled_line_in_text", doubtful)]


@pytest.mark.parametrize(
    "changed",
    [
        with_item("Clay", amount=f"1290.00 {EURO}"),
        vary(totals=(PLAIN.totals[0], ("Total", f"1290.00 {EURO}"))),
    ],
    ids=["items", "total"],
)
def test_amounts_that_do_not_add_up(changed: MadeShop) -> None:
    assert list_warnings(changed) == [("amounts_do_not_add_up", None)]
