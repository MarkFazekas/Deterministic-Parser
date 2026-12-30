"""Tests of the sums of the blue design of billingo, whose amounts are all printed without decimals."""

from dataclasses import replace
from typing import Any

import pytest
from billingo_blue import (
    LANTERN,
    PLAIN,
    change_number,
    list_leftovers,
    list_warnings,
    make_single,
    read_complete,
    vary,
)
from made_billingo import MadeRow
from made_billingo_blue import CODE_ROW

LANTERN_RATE, CODE_RATE = PLAIN.rates
WRONG_NET = MadeRow(numbers=change_number(2, "7 376 Ft"))
WRONG_GROSS = MadeRow(numbers=change_number(4, "8 467 Ft"))
MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"


@pytest.mark.parametrize(
    ("net", "codes"),
    [
        # Two halves are the most that rounding does to a single piece, and both together never happen in the layout.
        ("500 Ft", []),
        ("501 Ft", [ROUNDING]),
        ("499 Ft", [ROUNDING]),
        ("502 Ft", [MISTAKE]),
        ("490 Ft", [MISTAKE]),
    ],
)
def test_single_piece_costs_its_unit_price(net: str, codes: list[str]) -> None:
    numbers = ("1 pcs", "500 Ft", net, "0%", net)

    assert list_warnings(make_single(numbers, net, "0 Ft", net)) == codes


@pytest.mark.parametrize(
    ("quantity", "net", "codes"),
    [
        ("3", "1 501 Ft", []),
        ("3", "1 502 Ft", [ROUNDING]),
        ("3", "1 503 Ft", [MISTAKE]),
        ("100", "50 005 Ft", []),
        ("100", "50 006 Ft", [ROUNDING]),
        ("100", "50 051 Ft", [MISTAKE]),
        ("1000", "500 005 Ft", []),
        ("1000", "500 400 Ft", [ROUNDING]),
        ("1000", "505 000 Ft", [MISTAKE]),
    ],
)
def test_tolerance_hardly_grows_with_the_quantity(quantity: str, net: str, codes: list[str]) -> None:
    numbers = (f"{quantity} pcs", "500 Ft", net, "0%", net)

    assert list_warnings(make_single(numbers, net, "0 Ft", net)) == codes


@pytest.mark.parametrize(
    ("gross", "is_right"),
    [
        ("1 149 Ft", False),
        ("1 151 Ft", True),
        ("1 152 Ft", True),
        ("1 153 Ft", False),
    ],
)
def test_vat_can_come_from_either_net_price(gross: str, *, is_right: bool) -> None:
    """The gross price is 1151.15 with the VAT of the printed net price, and up to 1151.7 with that of the exact one."""
    numbers = ("1 pcs", "1 001 Ft", "1 001 Ft", "15%", gross)
    codes = list_warnings(make_single(numbers, "1 001 Ft", "150 Ft", "1 151 Ft"))

    assert (MISTAKE not in codes) == is_right


@pytest.mark.parametrize(
    ("changes", "numbers"),
    [
        ({"rows": (LANTERN,), "rates": (LANTERN_RATE,)}, ("7276", "7693")),
        ({"net_total": "7 793 Ft"}, ("7693", "7793")),
        ({"rates": (("15% {rate_line}", "1 191 Ft"), CODE_RATE)}, ("1091.4", "1191")),
        ({"total": "8 884 Ft"}, ("8784", "8884")),
        ({"rows": (WRONG_NET, CODE_ROW)}, ("7276", "7376")),
        ({"rows": (WRONG_GROSS, CODE_ROW)}, ("8367.4", "8467")),
    ],
)
def test_wrong_sum_names_both_numbers(changes: dict[str, Any], numbers: tuple[str, str]) -> None:
    changed = vary(**changes)
    messages = [warning.message for warning in read_complete(changed).warnings]

    assert set(list_warnings(changed)) == {MISTAKE}
    first, second = numbers
    assert any(first in message and second in message for message in messages)


@pytest.mark.parametrize(
    ("net_total", "vat", "total", "codes"),
    [
        # Ten rows of 101 and 111. Up to about three are usual, and five are possible.
        ("1 010 Ft", "101 Ft", "1 111 Ft", []),
        ("1 005 Ft", "101 Ft", "1 106 Ft", [ROUNDING, ROUNDING]),
        ("1 020 Ft", "101 Ft", "1 121 Ft", [MISTAKE, MISTAKE]),
        # The VAT is hardly further off than one, because it is a small part of the amounts.
        ("1 010 Ft", "100 Ft", "1 110 Ft", [ROUNDING]),
        ("1 009 Ft", "98 Ft", "1 107 Ft", [MISTAKE]),
    ],
)
def test_many_rounded_rows_may_differ_a_little(net_total: str, vat: str, total: str, codes: list[str]) -> None:
    numbers = ("1 pcs", "101 Ft", "101 Ft", "10%", "111 Ft")
    single = make_single(numbers, net_total, vat, total)
    rows = tuple(MadeRow(numbers=numbers) for _ in range(10))
    many = replace(single, rows=rows, comment=(), stamp="")

    assert list_warnings(many) == codes


@pytest.mark.parametrize("total", ["8 785 Ft", "8 783 Ft"])
def test_totals_that_nearly_agree_are_a_warning(total: str) -> None:
    changed = vary(total=total)

    assert list_warnings(changed) == [ROUNDING]
    message = read_complete(changed).warnings[0].message
    assert "8784" in message
    assert total.replace(" ", "")[:4] in message


def test_missing_rates_are_a_warning() -> None:
    assert list_warnings(vary(rates=())) == ["part_missing"]


@pytest.mark.parametrize(
    "rates",
    [(LANTERN_RATE,), (LANTERN_RATE, LANTERN_RATE), (*PLAIN.rates, ("5% {rate_line}", "0 Ft"))],
)
def test_rates_that_do_not_fit_the_items_are_leftovers(rates: tuple[tuple[str, str], ...]) -> None:
    assert list_leftovers(vary(rates=rates))


@pytest.mark.parametrize(
    "changes",
    [
        {"net_total": "7 693,00 Ft"},
        {"net_total": "7 693 EUR"},
        {"total": "Paid"},
        {"total": "8784 Ft"},
        {"rates": (("DEPOSIT:", "1 091 Ft"), CODE_RATE)},
        {"words": {"total": "DEPOSIT:"}},
        {"words": {"net_total": "TOTAL DUE:"}},
    ],
)
def test_other_total_is_a_leftover(changes: dict[str, Any]) -> None:
    assert list_leftovers(vary(**changes))
