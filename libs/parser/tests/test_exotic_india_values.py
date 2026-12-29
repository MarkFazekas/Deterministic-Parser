"""Tests of the values of Invoice / Exotic India, and of texts that stand beside or below a value."""

from typing import TYPE_CHECKING

import pytest
from exotic_india import (
    PLAIN,
    join_leftovers,
    list_leftovers,
    list_warnings,
    read_fields,
    read_incomplete,
    vary,
)

if TYPE_CHECKING:
    from made_web_orders import ExtraText, Lines, MadeItem, MadeOrder

TILE, BRUSH = PLAIN.items
ADJUSTMENT, TOTAL = PLAIN.totals
LABELS = (
    "INVOICE NO. 5",
    "Items ordered",
    "Quantity: 5",
    "Adjustments (Coupon)",
    "Order Total 5",
    "Exporter address",
    "BILLING ADDRESS",
)
# The first line is as wide as the column of the names.
WRAPPED = (("ZZ1: Pottery tile with a pattern of leaves and very small blue", "rivers"), "EUR 40.00", ("Quantity: 2",))
UNCLEAR_DETAILS = ((), ("Clay",), ("Clay", "Weight: 5"), ("Quantity: 5", "Quantity: 2"))
UNCLEAR_QUANTITIES = ("1 5", "1,5", "1.500", "one", "-1", "01", "1 pc", "1 Weight: 3")
NAME = ("ZZ1: Tile",)
LONG_NUMBER = f"{'T' * 69}7"


def with_item(names: Lines, amount: str, details: Lines) -> MadeOrder:
    item: MadeItem = (names, amount, details)
    return vary(items=(item, BRUSH))


@pytest.mark.parametrize(
    "printed",
    ["3 Aug 2031", "08/03/2031", "Feb 30, 2031", "Aug 3, 31", "August 3, 2031", "Aug 3 2031", "Due Aug 3, 2031"],
)
def test_unclear_date_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(day=printed)) == [printed]


@pytest.mark.parametrize(
    "printed",
    [
        "$ 40.00",
        "$40.00",
        "No$40.00",
        "40.00",
        "40.00 EUR",
        "XYZ 40.00",
        "EUR 1.234",
        "EUR 40.0",
        "EUR .50",
        "EUR -40.00",
        "EUR 1,040.00",
        "EUR 040.00",
        "(-)EUR 40.00",
        "- EUR 40.00",
        "EUR 40.00 5",
    ],
)
def test_unclear_amount_is_a_leftover(printed: str) -> None:
    answer = read_incomplete(with_item(NAME, printed, ("Quantity: 1",)))

    assert printed in [leftover.text for leftover in answer.leftovers]


@pytest.mark.parametrize("printed", UNCLEAR_QUANTITIES)
def test_unclear_quantity_is_a_leftover(printed: str) -> None:
    order = with_item(NAME, "EUR 40.00", (f"Quantity: {printed}",))

    assert printed in join_leftovers(order)


@pytest.mark.parametrize(
    ("printed", "amount"),
    [("EUR 40,00", "40.00"), ("EUR 40", "40"), ("EUR 1040.00", "1040.00")],
)
def test_forms_of_an_amount(printed: str, amount: str) -> None:
    items = read_fields(with_item(NAME, printed, ("Quantity: 1",)))["items"]

    assert items[0]["amount"] == amount  # type: ignore[index]


@pytest.mark.parametrize("printed", ["KWD 1,234", "EUR 45", "KWD 1.23"])
def test_total_in_dinars(printed: str) -> None:
    items = (BRUSH, (("ZZ3: Sponge",), "KWD 1.234", ("Quantity: 1",)))

    assert list_leftovers(vary(items=items, totals=(("Order Total", printed),)))


@pytest.mark.parametrize("printed", ["EUR 1.50", "(-)KWD 1.500", "-EUR 1.50", "(-) EUR 1.50", "(-)EUR 1.5"])
def test_unclear_adjustment_is_a_leftover(printed: str) -> None:
    adjustment = ("Adjustments (Coupon)", printed)

    assert printed in join_leftovers(vary(totals=(adjustment, TOTAL)))


def test_shared_currency_sign() -> None:
    items = ((NAME, "$40.00", ("Quantity: 1",)),)
    order = vary(items=items, totals=(("Order Total", "$40"),))
    fields = read_fields(order)

    assert (fields["currency_symbol"], fields["total"]) == ("$", "40")
    assert "currency" not in fields
    assert list_warnings(order) == ["ambiguous_currency"]


@pytest.mark.parametrize(
    ("printed", "leftover"),
    [
        ("INVOICE NO. T-501 ORDER 77", "T-501 ORDER 77"),
        ("INVOICE NO. T-501 BATCH NO. 77", "T-501 BATCH NO. 77"),
        ("INVOICE NO. T-501 Order: 77", "T-501 Order: 77"),
        ("INVOICE NO. T-501 5", "T-501 5"),
        ("INVOICE NO. Quantity: 5", "Quantity: 5"),
    ],
)
def test_text_behind_the_number_is_a_leftover(printed: str, leftover: str) -> None:
    assert leftover in list_leftovers(vary(number=(printed,)))


def test_long_number_and_name() -> None:
    number = ("INVOICE NO.", LONG_NUMBER[:62], LONG_NUMBER[62:])
    changes = {"items": (WRAPPED,), "totals": (("Order Total", "EUR 40"),)}
    fields = read_fields(vary(number=number, **changes))

    assert fields["invoice_number"] == "\n".join(number[1:])
    name = "\n".join(WRAPPED[0])
    assert fields["items"][0]["name"] == name  # type: ignore[index]


@pytest.mark.parametrize("line", ["5", "77", "Paid"])
def test_line_below_a_short_text_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(number=("INVOICE NO. T-501", line)))
    assert line in list_leftovers(with_item(("ZZ1: Tile", line), "EUR 40.00", ("Quantity: 2",)))
    assert line in list_leftovers(vary(greeting=("Hey Sam,", line)))
    details = ("Quantity: 2", line)
    assert line in join_leftovers(with_item(NAME, "EUR 40.00", details))


@pytest.mark.parametrize("details", UNCLEAR_DETAILS)
def test_item_without_a_clear_quantity(details: tuple[str, ...]) -> None:
    assert list_leftovers(with_item(NAME, "EUR 40.00", details))


def test_quantity_without_a_number() -> None:
    answer = read_incomplete(with_item(NAME, "EUR 40.00", ("Quantity:",)))

    assert "quantity" in str(answer.failure)


def test_item_without_an_amount_is_a_leftover() -> None:
    assert "ZZ1: Tile" in join_leftovers(with_item(NAME, "", ("Quantity: 2",)))


@pytest.mark.parametrize("label", LABELS)
@pytest.mark.parametrize("name", ["exporter", "billing", "message", "greeting", "name", "details"])
def test_label_in_a_text_is_a_leftover(name: str, label: str) -> None:
    changes: dict[str, MadeOrder] = {
        "exporter": vary(exporter=("Maple Test Goods", label)),
        "billing": vary(billing=(label, "Sam Placeholder")),
        "message": vary(message=(label,)),
        "greeting": vary(greeting=(f"Hey {label},",)),
        "name": with_item((label,), "EUR 40.00", ("Quantity: 2",)),
        "details": with_item(NAME, "EUR 40.00", (label, "Quantity: 2")),
    }

    assert label in join_leftovers(changes[name])


@pytest.mark.parametrize("name", ["exporter", "billing"])
def test_label_behind_a_full_stop_is_a_leftover(name: str) -> None:
    order = vary(**{name: ("Maple Test Goods", "Hut.Order Total 17")})

    assert "Hut.Order Total 17" in join_leftovers(order)


@pytest.mark.parametrize("name", ["exporter", "billing"])
def test_usual_label_in_an_email_address_is_no_label(name: str) -> None:
    order = vary(**{name: ("Maple Test Goods", "invoice@hut.example")})

    assert read_fields(order)[f"{name}_address"] == "Maple Test Goods\ninvoice@hut.example"
    assert not list_warnings(order)


@pytest.mark.parametrize("name", ["exporter", "billing"])
def test_unknown_label_in_an_address_is_a_warning(name: str) -> None:
    order = vary(**{name: ("Maple Test Goods", "VAT ID: QQ000", "c/o: Sam")})

    assert read_fields(order)[f"{name}_address"] == "Maple Test Goods\nVAT ID: QQ000\nc/o: Sam"
    assert list_warnings(order) == ["labelled_line_in_text"]


@pytest.mark.parametrize(
    "extra",
    [
        (95.5, 20, "Paid", 9.75),
        (95.5, 100, "Paid", 18),
        (400, 135, "Paid", 9.75),
        (360, 183, "Paid", 9.75),
        (400, 183, "Paid", 9.75),
        (280, 198, "5", 9.75),
        (330, 274.5, "5", 9.75),
        (293, 289, "5", 9.75),
        (293, 274.5, "5", 6),
        (190, 326.25, "5", 9.75),
        (95.5, 345, "5", 10.5),
        (300, 365.25, "5", 10.5),
        (430, 365.25, "5", 10.5),
        (490, 383, "5", 10.5),
        (490, 380, "5.00", 10.5),
        (95.5, 419, "5", 9),
        (148, 407, "5", 9),
        (300, 407, "5", 9),
        (95.5, 490, "5", 9),
        (95.5, 500, "5", 10.5),
        (165, 549, "5", 10.5),
        (300, 549, "5", 10.5),
        (430, 549, "5", 10.5),
        (490, 564, "5", 10.5),
        (95.5, 564, "5", 10.5),
        (298, 617, "5", 9.75),
        (300, 640, "Paid", 9.75),
        (120, 700, "Paid", 9.75),
        (95.5, 700, "Paid", 9.75),
        (400, 685, "Paid", 9.75),
    ],
)
def test_foreign_text_is_a_leftover(extra: ExtraText) -> None:
    assert extra[2] in join_leftovers(vary(extra=(extra,)))
