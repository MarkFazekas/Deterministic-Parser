"""Tests of the rows of billingo and of the sums that prove them."""

from typing import TYPE_CHECKING, Any

import pytest
from billingo import (
    KITE,
    PLAIN,
    change_number,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    vary_row,
)
from made_billingo import CODE_ROW, MadeRow

if TYPE_CHECKING:
    from made_billingo import MadeInvoice

QUANTITY = 0
UNIT_PRICE = 1
NET = 2
RATE = 3
GROSS = 4
KITE_RATE, CODE_RATE = PLAIN.rates
WRAPPED = "Paper kite with\na long tail"


def read_first(invoice: MadeInvoice) -> dict[str, Any]:
    first: dict[str, Any] = read_fields(invoice)["items"][0]
    return first


@pytest.mark.parametrize("name", ["Paper kite", WRAPPED, f"{WRAPPED}\nand a reel"])
@pytest.mark.parametrize("note", [(), ("Red",), ("Red", "With a long tail")])
def test_numbers_beside_a_long_name_belong_to_it(name: str, note: tuple[str, ...]) -> None:
    changed = vary_row(name=name, note=note)
    first, second = read_fields(changed)["items"]

    assert (first["name"], first["gross"]) == (name, "9782.46")
    assert first.get("note") == ("\n".join(note) or None)
    assert (second["name"], second["gross"]) == ("Handling", "613")
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    ("printed", "quantity", "unit"),
    [
        ("3 m2", "3", "m2"),
        ("3 days/month", "3", "days/month"),
        ("3,0 pcs", "3.0", "pcs"),
    ],
)
def test_quantity_has_a_unit(printed: str, quantity: str, unit: str) -> None:
    first = read_first(vary_row(numbers=change_number(QUANTITY, printed)))

    assert (first["quantity"], first["unit"]) == (quantity, unit)


@pytest.mark.parametrize(
    ("place", "printed"),
    [
        (QUANTITY, "3"),
        (QUANTITY, "pcs"),
        (QUANTITY, "3 pcs 4"),
        (QUANTITY, "3 pcs Paid"),
        (QUANTITY, "3.0 pcs"),
        (QUANTITY, "1000 pcs"),
        (UNIT_PRICE, "2717,35 Ft"),
        (UNIT_PRICE, "2 717,35 EUR"),
        (UNIT_PRICE, "2 717,35"),
        (NET, "8 152,051 Ft"),
        (NET, "8 15,05 Ft"),
        (RATE, "20"),
        (RATE, "trl"),
        (RATE, "120%"),
        (GROSS, "Paid"),
        # Only a name has several lines.
        (QUANTITY, "3\n000 pcs"),
        (UNIT_PRICE, "2 717,35\nFt"),
        (NET, "8\n152,05 Ft"),
        (RATE, "TR\nL"),
        (GROSS, "9\n782,46 Ft"),
    ],
)
def test_uncertain_number_is_a_leftover(place: int, printed: str) -> None:
    assert list_leftovers(vary_row(numbers=change_number(place, printed)))


@pytest.mark.parametrize("name", ["Paper kite", WRAPPED])
@pytest.mark.parametrize("left", [240.0, 325.0, 400.0, 445.0, 540.0])
@pytest.mark.parametrize("distance", [-12, -6, 6, 12])
def test_stray_number_joins_no_other_one(name: str, left: float, distance: float) -> None:
    """A price of zero proves nothing, so only the places can keep the numbers apart."""
    free = MadeRow(name=name, numbers=("3 pcs", "0 Ft", "0 Ft", "20%", "0 Ft"))
    middle = 437.9 + 6 * name.count("\n")
    changed = vary(
        rows=(free, CODE_ROW),
        rates=(("20% {rate_line}", "0 Ft"), CODE_RATE),
        **dict.fromkeys(("total", "net_total", "large"), "613 Ft"),
    )
    stray = (1, left, middle + distance, "000", 10.2)

    assert not list_warnings(changed)
    assert list_leftovers(vary(**{**_as_changes(changed), "extra": (stray,)}))


def _as_changes(invoice: MadeInvoice) -> dict[str, Any]:
    names = ("rows", "rates", "total", "net_total", "large")
    return {name: getattr(invoice, name) for name in names}


@pytest.mark.parametrize("sign", ["", "-"])
@pytest.mark.parametrize(
    ("net", "gross"),
    [
        ("7", "8,4"),
        ("700", "840"),
        ("70 000,25", "84 000,3"),
        ("700 000,25", "840 000,3"),
        # Here the columns are nearer to each other than in any known document.
        ("7 000 000,25", "8 400 000,3"),
    ],
)
def test_row_with_large_amounts_is_read(sign: str, net: str, gross: str) -> None:
    signed = [f"{sign}{amount} Ft" for amount in (net, gross)]
    quantity, price = f"{sign}1 pcs", f"{net} Ft"
    cells = (quantity, price, signed[0], "20%", signed[1])
    first = read_first(vary_row(numbers=cells))

    assert first["quantity"] == f"{sign}1"
    without_gaps = net.replace(" ", "")
    assert first["net"] == sign + without_gaps.replace(",", ".")


@pytest.mark.parametrize("ending", ["", "ii", "iii"])
def test_name_that_nearly_reaches_the_quantity_is_read(ending: str) -> None:
    name = "a" * 28 + ending
    first = read_first(vary_row(name=name))

    assert (first["name"], first["quantity"]) == (name, "3")


def test_quantity_directly_behind_a_word_is_a_leftover() -> None:
    assert list_leftovers(vary_row(numbers=change_number(QUANTITY, "reel 3 pcs")))


@pytest.mark.parametrize(
    ("gross", "is_right"),
    [
        ("1,5 Ft", True),
        ("1,51 Ft", True),
        ("1,52 Ft", False),
    ],
)
def test_vat_can_come_from_either_net_price(gross: str, *, is_right: bool) -> None:
    """The gross price is 1.50 with the VAT of the printed net price, and 1.51 with the exact one of 1.0049."""
    row = MadeRow(numbers=("1 pcs", "1,0049 Ft", "1 Ft", "50%", gross))
    totals = {"net_total": "1 Ft", "total": "2 Ft", "large": "2 Ft"}
    rates = (("50% {rate_line}", "1 Ft"),)
    codes = list_warnings(vary(rows=(row,), rates=rates, **totals))

    assert ("amounts_do_not_add_up" not in codes) == is_right


@pytest.mark.parametrize(
    ("quantity", "codes"),
    [
        ("1,000 pcs", ["ambiguous_number"]),
        ("-2,500 pcs", ["ambiguous_number"]),
        ("1 000 pcs", []),
        ("2,5 pcs", []),
        ("2,5000 pcs", []),
    ],
)
def test_quantity_of_a_free_item_can_be_ambiguous(quantity: str, codes: list[str]) -> None:
    """The comma could be one of thousands, and without a price no sum says which it is."""
    free = MadeRow(numbers=(quantity, "0 Ft", "0 Ft", "20%", "0 Ft"))

    assert list_warnings(vary(rows=(*PLAIN.rows, free))) == codes


def test_price_proves_a_quantity_with_three_decimals() -> None:
    assert not list_warnings(vary_row(numbers=change_number(QUANTITY, "3,000 pcs")))


@pytest.mark.parametrize("start", [0, 2, 7])
def test_wrong_row_number_is_a_leftover(start: int) -> None:
    assert "Paper kite" in list_leftovers(vary(start=start))


@pytest.mark.parametrize("quantity", ["3", "1 000"])
def test_wrong_net_price_is_named_for_any_quantity(quantity: str) -> None:
    """The tolerance does not grow with the quantity: 1 000 times 5 is not 5 471."""
    numbers = (f"{quantity} pcs", "5 Ft", "5 471 Ft", "TRL", "5 471 Ft")
    totals = dict.fromkeys(("total", "net_total", "large"), "5 471 Ft")
    row = MadeRow(numbers=numbers)
    changed = vary(rows=(row,), rates=(CODE_RATE,), **totals)

    assert list_warnings(changed) == ["amounts_do_not_add_up"]
    assert "5471" in read_complete(changed).warnings[0].message


@pytest.mark.parametrize(
    ("changes", "numbers"),
    [
        ({"rows": (KITE,), "rates": (KITE_RATE,)}, ("8152.05", "8765")),
        ({"net_total": "8 865 Ft"}, ("8765.05", "8865")),
        ({"rates": (("20% {rate_line}", "1 730 Ft"), CODE_RATE)}, ("1630.41", "1730")),
        ({"total": "10 495 Ft", "large": "10 495 Ft"}, ("10395.46", "10495")),
    ],
)
def test_wrong_sum_names_both_numbers(changes: dict[str, Any], numbers: tuple[str, str]) -> None:
    changed = vary(**changes)
    messages = [warning.message for warning in read_complete(changed).warnings]

    assert set(list_warnings(changed)) == {"amounts_do_not_add_up"}
    first, second = numbers
    assert any(first in message and second in message for message in messages)


def test_rounding_of_the_totals_is_no_mistake() -> None:
    row = MadeRow(numbers=("1 pcs", "30,4 Ft", "30,4 Ft", "20%", "36,48 Ft"))
    other = MadeRow(name="Reel", numbers=("1 pcs", "10,3 Ft", "10,3 Ft", "5%", "10,82 Ft"))
    rates = (("20% {rate_line}", "6 Ft"), ("5% {rate_line}", "1 Ft"))
    totals = {"net_total": "41 Ft", "total": "47 Ft", "large": "47 Ft"}
    changed = vary(rows=(row, other), rates=rates, **totals)

    assert list_warnings(changed) == ["rounding_difference"]
    message = read_complete(changed).warnings[0].message
    assert "48" in message
    assert "47" in message


def test_two_different_totals_are_a_leftover() -> None:
    assert list_leftovers(vary(total="10 396 Ft"))


def test_missing_rates_are_a_warning() -> None:
    assert list_warnings(vary(rates=())) == ["part_missing"]


@pytest.mark.parametrize(
    "rates",
    [
        (KITE_RATE,),
        (KITE_RATE, KITE_RATE),
        (*PLAIN.rates, ("5% {rate_line}", "0 Ft")),
    ],
)
def test_rates_that_do_not_fit_the_items_are_leftovers(rates: tuple[tuple[str, str], ...]) -> None:
    assert list_leftovers(vary(rates=rates))


def test_currency_with_decimals() -> None:
    row = MadeRow(numbers=("2 pcs", "1,5 EUR", "3 EUR", "20%", "3,6 EUR"))
    rates = (("20% {rate_line}", "0,60 EUR"),)
    totals = {"net_total": "3,00 EUR", "total": "3,60 EUR", "large": "3,60 EUR"}
    fields = read_fields(vary(rows=(row,), rates=rates, **totals))

    assert (fields["currency"], fields["currency_symbol"]) == ("EUR", "EUR")
    assert fields["total"] == "3.60"
