"""Tests of the schema Invoice / Exotic India with made-up invoices; the samples are in `cases`."""

from dataclasses import replace
from itertools import combinations, repeat
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from exotic_india import PLAIN, join_leftovers, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_web_orders import MadeOrder, make_order

if TYPE_CHECKING:
    from collections.abc import Mapping

ADJUSTMENT, TOTAL = PLAIN.totals
TILE, BRUSH = PLAIN.items
FIELDS: Mapping[str, object] = MappingProxyType(
    {
        "invoice_number": "T-501",
        "issue_date": "2031-08-03",
        "currency": "EUR",
        "currency_symbol": "EUR",
        "total": "45",
        "customer_name": "Sam Placeholder",
        "items": [
            {"name": "ZZ1: Pottery tile", "details": "Clay\nBy hand", "quantity": "2", "amount": "40.00"},
            {"name": "ZZ2: Brush", "quantity": "1", "amount": "6.50"},
        ],
        "adjustment": "-1.50",
        "exporter_address": "Maple Test Goods\n8 Invented Lane\nPlaceholder Town",
        "billing_address": "Sam Placeholder\n31 Pretend Road",
    }
)
# What an invoice without an optional part has in its place, and the field that is empty then.
OPTIONAL_PARTS: Mapping[str, tuple[object, str]] = MappingProxyType(
    {
        "greeting": ((), "customer_name"),
        "number": (("INVOICE NO.",), "invoice_number"),
        "day": ("", "issue_date"),
        "totals": ((("Order Total", "EUR 46.50"),), "adjustment"),
        "exporter": ((), "exporter_address"),
        "billing": ((), "billing_address"),
    }
)
COUNTS = range(len(OPTIONAL_PARTS) + 1)
COMBINATIONS = tuple(missing for count in COUNTS for missing in combinations(OPTIONAL_PARTS, count))
# No label is known, as in a language that nobody has declared.
FOREIGN = MadeOrder(
    title="Bill",
    greeting=("Dear Sam Placeholder,",),
    message=("Your pretend order is here.",),
    number=("BILL NO. T-501",),
    heading="THINGS SENT",
    items=(
        (("ZZ1: Pottery tile",), "EUR 40.00", ("Clay", "By hand", "Pieces: 2")),
        (("ZZ2: Brush",), "EUR 6.50", ("Pieces: 1",)),
    ),
    totals=(("Reduction", "(-)EUR 1.50"), ("To pay", "EUR 45")),
    labels=("SENT BY", "PAID BY"),
)
FOREIGN_PARTS = ("title", "number", "heading", "totals", "labels")


def test_plain_invoice() -> None:
    answer = read_complete(PLAIN)

    assert read_fields(PLAIN) == FIELDS
    assert not answer.warnings
    assert [text.text for text in answer.variable_texts] == list(PLAIN.message)


@pytest.mark.parametrize("missing", COMBINATIONS, ids=" ".join)
def test_every_combination_of_optional_parts(missing: tuple[str, ...]) -> None:
    changes = {name: OPTIONAL_PARTS[name][0] for name in missing}
    expected = dict(FIELDS)
    for part in missing:
        expected.pop(OPTIONAL_PARTS[part][1])
    if "totals" in missing:
        expected["total"] = "46.50"

    assert read_fields(vary(**changes)) == expected


def test_no_items() -> None:
    fields = read_fields(vary(items=(), totals=(("Order Total", "EUR 0"),)))

    assert fields["total"] == "0"
    assert "items" not in fields or fields["items"] == []


def test_amounts_that_do_not_add_up() -> None:
    order = vary(totals=(ADJUSTMENT, ("Order Total", "EUR 45.01")))

    assert list_warnings(order) == ["amounts_do_not_add_up"]


def test_unknown_language() -> None:
    fields = dict(FIELDS)
    fields.pop("customer_name")

    assert read_fields(FOREIGN) == fields
    # The title, the heading, the number, two quantities, two totals and two addresses.
    expected = [*repeat("unknown_label", 9), "unknown_message"]
    assert sorted(list_warnings(FOREIGN)) == expected


@pytest.mark.parametrize(
    ("changes", "leftover"),
    [
        ({"title": "Bill 77"}, "Bill 77"),
        ({"heading": "THINGS SENT 77"}, "THINGS SENT 77"),
        ({"number": ("BILL 77 NO. T-501",)}, "BILL 77 NO. T-501"),
        ({"number": ("BILL NO. Paid",)}, "Paid"),
        ({"totals": (("Reduction 77", "(-)EUR 1.50"), ("To pay", "EUR 45"))}, "Reduction 77"),
        ({"totals": (("Reduction", "(-)EUR 1.50"), ("To pay 77", "EUR 45"))}, "To pay 77"),
        ({"labels": ("SENT BY 77", "PAID BY")}, "SENT BY 77"),
        ({"labels": ("SENT BY", "PAID BY 77")}, "PAID BY 77"),
    ],
)
def test_unknown_label_with_a_digit_is_a_leftover(changes: dict[str, object], leftover: str) -> None:
    assert leftover in join_leftovers(replace(FOREIGN, **changes))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "totals",
    [
        (("Reduction", "(-)EUR 1.50"), ("To pay", "EUR 44")),
        (("To pay", "EUR 45"),),
        (("Reduction", "(-)EUR 1.50"), ("Other", "(-)EUR 1"), ("To pay", "EUR 44")),
    ],
)
def test_totals_that_nothing_proves_are_leftovers(totals: tuple[tuple[str, str], ...]) -> None:
    changed = MadeOrder(
        title="Bill",
        greeting=(),
        number=("BILL NO. T-501",),
        heading="THINGS",
        items=FOREIGN.items,
        totals=totals,
        labels=FOREIGN.labels,
    )

    assert "To pay" in list_leftovers(changed)


@pytest.mark.parametrize("name", FOREIGN_PARTS)
def test_unknown_label_among_known_ones_is_a_leftover(name: str) -> None:
    printed = getattr(FOREIGN, name)

    assert list_leftovers(vary(**{name: printed}))


@pytest.mark.parametrize("name", FOREIGN_PARTS)
def test_known_label_among_unknown_ones(name: str) -> None:
    known = {part: getattr(FOREIGN, part) for part in FOREIGN_PARTS if part != name}

    assert list_leftovers(vary(items=FOREIGN.items, greeting=FOREIGN.greeting, **known))


@pytest.mark.parametrize(
    "changed",
    [
        vary(title="Credit Note"),
        vary(title="Quote"),
        vary(number=("BATCH NO. T-501",)),
        vary(heading="ITEMS RETURNED"),
        vary(labels=("SHIPPING ADDRESS", "BILLING ADDRESS")),
        vary(labels=("EXPORTER ADDRESS", "SHIPPING ADDRESS")),
        vary(labels=("BILLING ADDRESS", "EXPORTER ADDRESS")),
        vary(totals=(("Order Total", "EUR 45"), ("Adjustments (Coupon)", "(-)EUR 1.50"))),
        vary(totals=(("Order Total", "(-)EUR 1.50"), ("Adjustments (Coupon)", "EUR 45"))),
        vary(totals=(("Late fee", "EUR 1.50"), ("Order Total", "EUR 48"))),
        vary(totals=(ADJUSTMENT, ADJUSTMENT, TOTAL)),
        vary(totals=(ADJUSTMENT, ("Deposit", "EUR 1"), TOTAL)),
        vary(totals=(ADJUSTMENT, TOTAL, ("Amount due", "EUR 1"))),
        vary(totals=(ADJUSTMENT, ("Amount due", "EUR 45"))),
        vary(totals=(ADJUSTMENT,)),
    ],
)
def test_label_with_another_meaning_is_a_leftover(changed: MadeOrder) -> None:
    assert list_leftovers(changed)


def test_other_layout_is_unknown() -> None:
    assert isinstance(parse_pdf(make_order(vary(title="")), SHIPPED_LIBRARY), UnknownLayout)
