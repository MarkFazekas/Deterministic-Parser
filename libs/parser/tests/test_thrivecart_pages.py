"""Tests of the invoices of Invoice / ThriveCart whose totals or closing part start a new page."""

from dataclasses import replace
from typing import Any

import pytest
from deterministic_parser import SHIPPED_LIBRARY, Complete, parse_pdf
from made_carts import LEFT, SMALL, TOTAL, USUAL, ExtraText, MadeCart, MadeRow, make_cart
from thrivecart import PLAIN, list_warnings, read_fields, vary

TOTALS_TOP = 37.1
CLOSING_TOP = 29.5
# With so many rows, the closing part or the totals are the first that do not fit on the first page.
CLOSING_ROWS = 17
TOTALS_ROWS = 19
AMOUNT = 5
ROW = MadeRow(names=("Clay",), amount="$5.00")
NOTED = replace(ROW, notes=("Paid at once",))
LATER = replace(ROW, is_later=True)
ITEMS = (NOTED,) * 5 + (ROW,) * 6
# A repeated header of the table.
HEADER_TOP = 39.2
DESCRIPTION = (LEFT + 3, HEADER_TOP, "Description", USUAL)
HEADER = (DESCRIPTION, (508.8, HEADER_TOP, "Total", USUAL))
STRAYS = ("Paid", "$7.00")


def fill_page(count: int, **changes: Any) -> MadeCart:  # noqa: ANN401 -- the fields have different types
    """Makes an invoice with some rows and only a total."""
    return fill_with((ROW,) * count, **changes)


def fill_with(rows: tuple[MadeRow, ...], **changes: Any) -> MadeCart:  # noqa: ANN401 -- the fields have different types
    """Makes an invoice with these rows and only a total, which leaves out the later payments."""
    items = [row for row in rows if not row.is_later]
    total = f"${len(items) * AMOUNT}.00"
    totals = (("Total:", total),)
    return vary(rows=rows, amount=total, totals=totals, **changes)


PARTS = ("totals", "closing part")
TOTALS_MOVED = fill_page(TOTALS_ROWS, totals_top=TOTALS_TOP)
CLOSING_MOVED = fill_page(CLOSING_ROWS, closing_top=CLOSING_TOP)
MOVED = pytest.mark.parametrize("moved", [TOTALS_MOVED, CLOSING_MOVED], ids=PARTS)


def is_complete(cart: MadeCart) -> bool:
    return isinstance(parse_pdf(make_cart(cart), SHIPPED_LIBRARY), Complete)


@MOVED
def test_part_that_starts_a_page(moved: MadeCart) -> None:
    fields = read_fields(moved)

    assert len(fields["items"]) == len(moved.rows)
    assert fields["total"] == f"{len(moved.rows) * AMOUNT}.00"
    assert fields["support_contact"] == "help@maple.example"
    assert not list_warnings(moved)


def test_closing_part_without_a_contact() -> None:
    assert is_complete(replace(CLOSING_MOVED, support=()))


@pytest.mark.parametrize(
    ("rows", "more_buyer"),
    [
        ((NOTED,) * 8 + (ROW,) * 4, ("Floor",)),
        (ITEMS + (LATER,) * 2, ("Floor", "Room")),
    ],
    ids=["total at 724.8", "total at 725.5"],
)
def test_closing_part_that_just_did_not_fit(rows: tuple[MadeRow, ...], more_buyer: tuple[str, ...]) -> None:
    buyer = (*PLAIN.buyer, *more_buyer)

    assert is_complete(fill_with(rows, buyer=buyer, closing_top=CLOSING_TOP))


@pytest.mark.parametrize(
    "roomy",
    [
        fill_page(CLOSING_ROWS, totals_top=TOTALS_TOP),
        fill_page(CLOSING_ROWS - 1, closing_top=CLOSING_TOP),
        fill_page(CLOSING_ROWS - 3, closing_top=CLOSING_TOP),
        vary(totals_top=TOTALS_TOP),
        vary(closing_top=CLOSING_TOP),
    ],
)
def test_part_that_had_space_on_the_page_before(roomy: MadeCart) -> None:
    assert not is_complete(roomy)


@pytest.mark.parametrize("shift", [-8, -2, 2, 8, 300])
def test_part_at_another_place_of_the_page(shift: float) -> None:
    totals = replace(TOTALS_MOVED, totals_top=TOTALS_TOP + shift)
    closing = replace(CLOSING_MOVED, closing_top=CLOSING_TOP + shift)

    assert not is_complete(totals)
    assert not is_complete(closing)


@MOVED
@pytest.mark.parametrize("stray", STRAYS)
@pytest.mark.parametrize("left", [LEFT, 290, 505])
@pytest.mark.parametrize("top", [14, 24, 37.1, 48, 58, 108, 300])
def test_stray_text_around_the_part(top: float, left: float, stray: str, moved: MadeCart) -> None:
    text = (left, top, stray, SMALL)

    assert not is_complete(replace(moved, late_extra=(text,)))


@pytest.mark.parametrize("stray", STRAYS)
def test_stray_text_at_the_end_of_the_page_before(stray: str) -> None:
    beside = (505, 800, stray, SMALL)
    middle = (290, 800, stray, SMALL)

    assert not is_complete(replace(TOTALS_MOVED, extra=(beside,)))
    assert not is_complete(replace(CLOSING_MOVED, extra=(middle,)))


@MOVED
@pytest.mark.parametrize("wording", ["Page {number} of 9", "Page 1 of {count}", "Page 7", ""])
def test_page_number_that_does_not_fit(wording: str, moved: MadeCart) -> None:
    assert not is_complete(replace(moved, page_number=wording))


@pytest.mark.parametrize(
    "totals",
    [
        (("Total:", "$95.00"), ("Total:", "$95.00")),
        (("Balance:", "$95.00"),),
        (("Late fee:", "$5.00"), ("Total:", "$95.00")),
        (),
    ],
)
def test_totals_that_are_not_certain(totals: tuple[tuple[str, str], ...]) -> None:
    assert not is_complete(replace(TOTALS_MOVED, totals=totals))


@pytest.mark.parametrize("top", [TOTALS_TOP, CLOSING_TOP])
def test_second_copy_of_the_total(top: float) -> None:
    """The copy stands above the closing part, or in its place."""
    label = (443, top, "Total:", TOTAL)
    amount = (499, top, "$85.00", TOTAL)
    changed = replace(CLOSING_MOVED, closing_top=top + 36.7, late_extra=(label, amount))

    assert not is_complete(changed)


@pytest.mark.parametrize("header", [(), HEADER], ids=["only a number", "only a header"])
def test_page_without_content(header: tuple[ExtraText, ...]) -> None:
    one_page = vary(support=(), link="", notice="")

    assert is_complete(one_page)
    assert not is_complete(replace(one_page, closing_top=CLOSING_TOP, late_extra=header))
