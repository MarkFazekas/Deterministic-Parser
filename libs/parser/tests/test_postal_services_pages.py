"""Tests of the pages of Invoice / Postal Services: lost and doubled ones, and items that go on over a page break."""

from functools import partial
from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, UnknownLayout, parse_pdf
from made_postal_services import ROW, Drawn, MadeInvoice, make_invoice
from postal_services import BOTH, PLAIN, find_top, read_complete

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from made_postal_services import Order

# The header of the items on the first page and on the next ones, and the first item below it.
HEADER = 461.7
NEXT_HEADER = 113.7
FIRST_ITEM = 503.7
# From the first line of the page to the title of a table there.
TO_TITLE = 24
# The lines at the bottom of a page are below it.
BOTTOM = 750
END_OF_ITEMS = FIRST_ITEM + ROW * 11


def tear(drawn: Iterable[Drawn], lines: int) -> list[Drawn]:
    """Moves the last lines of the items and the totals to a page of their own, below a repeated header."""
    cut = END_OF_ITEMS - ROW * lines
    first = [text for text in drawn if text.page == 1]
    last = [text for text in drawn if text not in first]
    moved = cut_out(first, cut, BOTTOM)
    # A page starts with the number of the document and ends with the lines at the bottom.
    ends = [text for text in last if text not in cut_out(last, NEXT_HEADER, BOTTOM)]
    header = cut_out(first, HEADER, FIRST_ITEM)
    kept = [text for text in first if text not in moved]
    items = _lift(moved, cut - FIRST_ITEM + HEADER)
    repeated = _lift(header, HEADER)
    second = _turn((*ends, *repeated, *items), 2)
    return [*kept, *second, *_turn(last, 3)]


def cut_out(drawn: Iterable[Drawn], top: float, bottom: float) -> list[Drawn]:
    """Returns the texts from one height to another."""
    return [text for text in drawn if top < text.top + 1 < bottom]


def _turn(drawn: Iterable[Drawn], page: int) -> Iterator[Drawn]:
    for text in drawn:
        yield text._replace(page=page)


def _lift(drawn: Iterable[Drawn], top: float) -> Iterator[Drawn]:
    """Moves what stands at a height to where the header of a next page is."""
    for text in drawn:
        yield text._replace(top=text.top - top + NEXT_HEADER)


def make_torn(invoice: MadeInvoice, order: Order) -> bytes:
    """Makes a document with three pages."""
    is_known = invoice is PLAIN
    word = "Page" if is_known else "Sheet"
    changed = invoice.write(page_number=f"{word} 1/3", second_page_number=f"{word} 3/3")
    number = changed.texts["second_page_number"]._replace(text=f"{word} 2/3")

    def renumber(drawn: list[Drawn]) -> Iterator[Drawn]:  # noqa: WPS430 -- it needs the number
        for text in order(drawn):
            is_second = text.page == 2 and text.text.endswith("3/3")
            yield number if is_second else text

    return make_invoice(changed, renumber, pages=(1, 2, 3))


@BOTH
@pytest.mark.parametrize("lines", range(1, 11))
def test_items_over_a_page_break(invoice: MadeInvoice, lines: int) -> None:
    """The break moves through the lines of each item, also before the line about the price."""
    pdf = make_torn(invoice, partial(tear, lines=lines))

    answer = parse_as(Complete, pdf, SHIPPED_LIBRARY)

    assert answer.data == read_complete(invoice).data


@BOTH
def test_tables_over_a_page_break(invoice: MadeInvoice) -> None:
    """The second table starts a page of its own."""
    top = find_top(invoice, "details_title")

    def turn(drawn: Iterable[Drawn]) -> Iterable[Drawn]:  # noqa: WPS430 -- it needs the height
        second = [text for text in drawn if text.page == 2]
        moved = cut_out(second, top, BOTTOM)
        body = cut_out(second, NEXT_HEADER, BOTTOM)
        ends = [text for text in second if text not in body]
        kept = [text for text in drawn if text not in moved]
        lifted = _lift(moved, top - TO_TITLE)
        last = _turn((*ends, *lifted), 3)
        return (*kept, *last)

    answer = parse_as(Complete, make_torn(invoice, turn), SHIPPED_LIBRARY)

    assert answer.data == read_complete(invoice).data


@BOTH
@pytest.mark.parametrize("lost", [503.7, 517.7, 531.7, 545.7, 573.7, 629.7])
def test_lost_line_of_an_item(invoice: MadeInvoice, lost: float) -> None:
    """The lines of an item belong together, so the rest of one is no item."""

    def lose(drawn: Iterable[Drawn]) -> Iterable[Drawn]:  # noqa: WPS430 -- it needs the height
        gone = cut_out(drawn, lost, lost + 2)
        return tear([text for text in drawn if text not in gone], 5)

    pdf = make_torn(invoice, lose)

    assert isinstance(parse_pdf(pdf, SHIPPED_LIBRARY), Incomplete)


@BOTH
@pytest.mark.parametrize("pages", ["1", "112", "122", "21"])
def test_lost_or_doubled_page(invoice: MadeInvoice, pages: str) -> None:
    """The number of the page shows that there must be another one."""
    pdf = make_invoice(invoice, pages=list(map(int, pages)))

    assert not isinstance(parse_pdf(pdf, SHIPPED_LIBRARY), Complete)


def test_first_page_without_a_number() -> None:
    pdf = make_invoice(PLAIN.write(page_number=""), pages=(1,))

    assert isinstance(parse_pdf(pdf, SHIPPED_LIBRARY), UnknownLayout | Incomplete)


def test_second_page_alone() -> None:
    pdf = make_invoice(PLAIN, pages=(2,))

    assert isinstance(parse_pdf(pdf, SHIPPED_LIBRARY), UnknownLayout | Incomplete)


@BOTH
def test_only_page_that_says_so(invoice: MadeInvoice) -> None:
    """All originals have a second page, so a document without one has a warning, whatever its page number says."""
    page = invoice.texts["page_number"].text.replace("1/2", "1/1")
    pdf = make_invoice(invoice.write(page_number=page), pages=(1,))
    answer = parse_as(Complete, pdf, SHIPPED_LIBRARY)

    messages = [warning.message for warning in answer.warnings if warning.code == "part_missing"]
    assert len(messages) == 1
    assert "post offices, days of the post offices and name of the seller at the end" in messages[0]
