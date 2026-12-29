"""Tests of what the rows of the older design of billingo have of their own: rounding, deductions and free columns."""

from dataclasses import replace
from types import MappingProxyType

import pytest
from billingo_grey import KITE, PLAIN, change_number, list_leftovers, list_warnings, read_fields, vary, vary_row

RATE_LABEL = "27% {rate_line}"
TOTALS = MappingProxyType({"net_total": "100 Ft", "total": "127 Ft"})
WIDE_NAME = (300, 380, 450, 480, 556.1)
NARROW_NAME = (200, 300, 400, 440, 556.1)


@pytest.mark.parametrize(
    ("numbers", "codes"),
    [
        # The seller lets the rows be rounded to whole ones.
        (("3 pcs", "33,3333 Ft", "100 Ft", "27%", "127 Ft"), []),
        (("1 pcs", "99,6063 Ft", "100 Ft", "27%", "127 Ft"), []),
        (("1 pcs", "99,6063 Ft", "99,61 Ft", "27%", "126,5 Ft"), []),
        # A row with decimals is rounded to them.
        (("1 pcs", "99,6063 Ft", "100 Ft", "27%", "126,5 Ft"), ["amounts_do_not_add_up"]),
        (("1 pcs", "99,4 Ft", "100 Ft", "27%", "127 Ft"), ["amounts_do_not_add_up"]),
        (("1 pcs", "100 Ft", "100 Ft", "27%", "128 Ft"), ["amounts_do_not_add_up"]),
    ],
)
def test_rows_may_be_rounded_to_whole_ones(numbers: tuple[str, ...], codes: list[str]) -> None:
    row = replace(KITE, numbers=numbers)
    rates = ((RATE_LABEL, "27 Ft"),)
    found = list_warnings(vary(rows=(row,), rates=rates, **TOTALS))

    assert sorted(set(found)) == codes


def test_deducted_advance_is_a_negative_row() -> None:
    first = replace(KITE, numbers=("1 pcs", "787,4016 Ft", "787 Ft", "27%", "1 000 Ft"))
    deducted = ("1 pcs", "-787,4016 Ft", "-787 Ft", "27%", "-1 000 Ft")
    rows = (first, replace(first, name="Advance", numbers=deducted))
    rates = ((RATE_LABEL, "0 Ft"),)
    changed = vary(rows=rows, rates=rates, net_total="0 Ft", total="0 Ft")

    items = read_fields(changed)["items"]
    assert [row["gross"] for row in items] == ["1000", "-1000"]
    assert not list_warnings(changed)


def test_quantity_may_have_no_unit() -> None:
    changed = vary_row(numbers=change_number(0, "3"))

    first, _ = read_fields(changed)["items"]
    assert (first["quantity"], "unit" in first) == ("3", False)
    assert not list_warnings(changed)


@pytest.mark.parametrize("ends", [WIDE_NAME, NARROW_NAME])
def test_places_of_the_columns_depend_on_the_content(ends: tuple[float, ...]) -> None:
    assert read_fields(vary(ends=ends)) == read_fields(PLAIN)


def test_text_across_an_edge_is_a_leftover() -> None:
    assert list_leftovers(vary_row(name="a very long name of a kite that goes on across the edge"))
