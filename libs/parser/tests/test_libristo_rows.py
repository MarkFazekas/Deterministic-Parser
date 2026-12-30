"""Checks the table of Invoice / Libristo as a whole, also where it goes on on another page."""

from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Incomplete, UnknownLayout
from libristo import (
    BOTH,
    PLAIN,
    list_leftovers,
    list_warnings,
    put,
    read_fields,
    read_part,
    swap,
    vary,
    with_many_items,
)
from made_libristo import ITEMS, MadeRow, MadeSale, make_sale

if TYPE_CHECKING:
    from made_libristo import Pages

ROW = "The Lantern Maker of Nowhere 9790000004818"
LAST_ROWS = frozenset(("shipping", "discount", "rounding"))
OTHER_PAGES = ((1,), (1, 1, 2), (1, 2, 2))
OTHER_ORDERS = ((0, 1), (0, 2), (1, 2))
HEADERS = (*OTHER_ORDERS, (0, 3), (2, 3))
# With these the last item, the last rows and the summary move to the next page one after the other.
COUNTS = (18, 21, 24, 26, 27, 28, 29, 30, 31, 58)


@BOTH
def test_last_rows_are_no_items(sale: MadeSale) -> None:
    fields = read_fields(sale)

    assert fields["shipping"] == "990.30"
    assert fields["discount"] == "-1506.80"
    assert fields["rounding"] == "0.75"
    assert fields["carrier"] == "Rowing boat"
    assert len(fields["items"]) == len(ITEMS)


@pytest.mark.parametrize("row", PLAIN.last_rows)
@BOTH
def test_last_row_among_the_items(sale: MadeSale, row: MadeRow) -> None:
    left = list_leftovers(put(sale, "items", 0, row))

    assert row.names[0] in left


@pytest.mark.parametrize("places", OTHER_ORDERS)
@BOTH
def test_exchanged_last_rows(sale: MadeSale, places: tuple[int, int]) -> None:
    fields = read_part(swap(sale, "last_rows", places))

    assert not LAST_ROWS & fields.keys()


def test_unknown_last_row_in_a_known_language() -> None:
    row = MadeRow(("Late fee",), "", "1|0 %|5,00 Ft|5,00 Ft")

    rows = (*PLAIN.last_rows, row)

    assert "Late fee" in list_leftovers(vary(last_rows=rows))


@pytest.mark.parametrize("place", [0, 1, 2, 3, 4])
def test_header_without_a_label(place: int) -> None:
    assert ROW in list_leftovers(put(PLAIN, "header", place, ""))


@pytest.mark.parametrize("places", HEADERS)
def test_exchanged_headers(places: tuple[int, int]) -> None:
    assert "items" not in read_part(swap(PLAIN, "header", places))


@pytest.mark.parametrize("count", COUNTS)
@BOTH
def test_page_break_moves_through_the_document(sale: MadeSale, count: int) -> None:
    long = with_many_items(sale, count)
    fields = read_fields(long)

    assert not list_warnings(long)
    assert len(fields["items"]) == count
    assert fields.keys() >= LAST_ROWS


@pytest.mark.parametrize("order", OTHER_PAGES)
def test_lost_or_repeated_page(order: Pages) -> None:
    pdf = make_sale(with_many_items(PLAIN, 30), order=order)

    parse_as(Incomplete, pdf, SHIPPED_LIBRARY)


def test_first_page_lost() -> None:
    pdf = make_sale(with_many_items(PLAIN, 30), order=(2,))

    parse_as(UnknownLayout, pdf, SHIPPED_LIBRARY)


def test_no_items() -> None:
    zero = tuple(row._replace(cells="1|0 %|0,00 Ft|0,00 Ft") for row in PLAIN.last_rows)

    assert "Discount" in list_leftovers(vary(items=(), last_rows=zero))
