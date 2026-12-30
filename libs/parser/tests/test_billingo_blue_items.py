"""Tests of the rows of the blue design of billingo."""

from typing import TYPE_CHECKING, Any

import pytest
from billingo_blue import (
    PLAIN,
    change_number,
    list_leftovers,
    list_warnings,
    make_single,
    read_fields,
    vary,
    vary_row,
)
from made_billingo import MadeRow
from made_billingo_blue import CODE_ROW

if TYPE_CHECKING:
    from made_billingo_blue import MadeInvoice

QUANTITY = 0
UNIT_PRICE = 1
NET = 2
RATE = 3
GROSS = 4
_, CODE_RATE = PLAIN.rates
WRAPPED = "Tin lantern with\na glass door"


def read_first(invoice: MadeInvoice) -> dict[str, Any]:
    rows: list[dict[str, Any]] = read_fields(invoice)["items"]
    return rows[0]


@pytest.mark.parametrize("lines", range(1, 6))
@pytest.mark.parametrize("note", [(), ("Green",), ("Green", "With a glass door")])
def test_numbers_beside_a_long_name_belong_to_it(lines: int, note: tuple[str, ...]) -> None:
    name = "\n".join(f"Tin lantern {line}" for line in range(lines))
    changed = vary_row(name=name, note=note)
    first, second = read_fields(changed)["items"]

    assert (first["name"], first["gross"]) == (name, "8367")
    assert first.get("note") == ("\n".join(note) or None)
    assert (second["name"], second["gross"]) == ("Wrapping", "417")
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    ("printed", "quantity", "unit"),
    [("4 m2", "4", "m2"), ("4 days/month", "4", "days/month"), ("4.0 pcs", "4.0", "pcs")],
)
def test_quantity_has_a_unit(printed: str, quantity: str, unit: str) -> None:
    first = read_first(vary_row(numbers=change_number(QUANTITY, printed)))

    assert (first["quantity"], first["unit"]) == (quantity, unit)


@pytest.mark.parametrize(
    ("place", "printed"),
    [
        (QUANTITY, "4"),
        (QUANTITY, "pcs"),
        (QUANTITY, "4 pcs 5"),
        (QUANTITY, "4 pcs Paid"),
        (QUANTITY, "4,0 pcs"),
        (QUANTITY, "4 000 pcs"),
        (UNIT_PRICE, "1819 Ft"),
        (UNIT_PRICE, "1 819,00 Ft"),
        (UNIT_PRICE, "1.312 Ft"),
        (UNIT_PRICE, "1 819 EUR"),
        (UNIT_PRICE, "1 819"),
        (NET, "7 27 Ft"),
        (NET, "-0 Ft"),
        (RATE, "15"),
        (RATE, "xmt"),
        (RATE, "115%"),
        (GROSS, "Paid"),
        # Only a name has several lines.
        (QUANTITY, "4\n000 pcs"),
        (UNIT_PRICE, "1 819\nFt"),
        (NET, "7\n276 Ft"),
        (RATE, "XM\nT"),
        (GROSS, "8\n367 Ft"),
    ],
)
def test_uncertain_number_is_a_leftover(place: int, printed: str) -> None:
    assert list_leftovers(vary_row(numbers=change_number(place, printed)))


@pytest.mark.parametrize("name", ["Tin lantern", WRAPPED])
@pytest.mark.parametrize("left", [215.0, 300.0, 390.0, 438.0, 541.2])
@pytest.mark.parametrize("distance", [-12, -6, 6, 12])
def test_stray_number_joins_no_other_one(name: str, left: float, distance: float) -> None:
    """A price of zero proves nothing, so only the places can keep the numbers apart."""
    free = MadeRow(name=name, numbers=("4 pcs", "0 Ft", "0 Ft", "15%", "0 Ft"))
    middle = 358 + 6 * name.count("\n")
    changes: dict[str, Any] = {
        "rows": (free, CODE_ROW),
        "rates": (("15% {rate_line}", "0 Ft"), CODE_RATE),
        **dict.fromkeys(("total", "net_total"), "417 Ft"),
    }
    stray = (1, left, middle + distance, "000", 9)

    assert not list_warnings(vary(**changes))
    assert list_leftovers(vary(**changes, extra=(stray,)))


@pytest.mark.parametrize("place", [QUANTITY, UNIT_PRICE, NET, RATE, GROSS])
def test_row_without_one_of_its_numbers_is_a_leftover(place: int) -> None:
    assert list_leftovers(vary_row(numbers=change_number(place, "")))


@pytest.mark.parametrize("sign", ["", "-"])
@pytest.mark.parametrize("net", ["7", "70", "700", "7 000", "70 000", "7 000 000", "70 000 000"])
def test_row_with_large_amounts_is_read(sign: str, net: str) -> None:
    signed = f"{sign}{net} Ft"
    numbers = (f"{sign}1 pcs", f"{net} Ft", signed, "0%", signed)
    first = read_first(make_single(numbers, signed, "0 Ft", signed))

    assert first["quantity"] == f"{sign}1"
    without_gaps = net.replace(" ", "")
    assert first["net"] == first["gross"] == sign + without_gaps


@pytest.mark.parametrize("ending", ["", "i"])
def test_name_that_nearly_reaches_the_quantity_is_read(ending: str) -> None:
    name = f"{'a' * 32}{ending}"
    first = read_first(vary_row(name=name))

    assert first["name"] == name
    assert first["quantity"] == "4"


def test_quantity_directly_behind_a_word_is_a_leftover() -> None:
    assert list_leftovers(vary_row(numbers=change_number(QUANTITY, "door 4 pcs")))


@pytest.mark.parametrize(
    ("quantity", "codes"),
    [
        ("1.000 pcs", ["ambiguous_number"]),
        ("-2.500 pcs", ["ambiguous_number"]),
        ("1000 pcs", []),
        ("2.5 pcs", []),
        ("2.5000 pcs", []),
    ],
)
def test_quantity_of_a_free_item_can_be_ambiguous(quantity: str, codes: list[str]) -> None:
    """The point could be one of thousands, and without a price no sum says which it is."""
    free = MadeRow(numbers=(quantity, "0 Ft", "0 Ft", "15%", "0 Ft"))

    assert list_warnings(vary(rows=(*PLAIN.rows, free))) == codes


def test_price_proves_a_quantity_with_three_decimals() -> None:
    assert not list_warnings(vary_row(numbers=change_number(QUANTITY, "4.000 pcs")))


@pytest.mark.parametrize("symbol", ["EUR", "USD", "$"])
def test_currency_with_decimals_needs_them(symbol: str) -> None:
    """The layout rounds every amount, so an amount of such a currency would be wrong without a word."""
    price = f"60 {symbol}"
    numbers = ("1 pcs", price, price, "0%", price)

    assert list_leftovers(make_single(numbers, price, f"0 {symbol}", price))
