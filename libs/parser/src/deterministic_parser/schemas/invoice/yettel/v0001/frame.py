"""Finds what stands at a fixed place on the pages: the title, the amount to pay and the page number."""

from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    LARGE,
    LEFT,
    SMALL,
    TINY,
    ends_at,
    is_text,
    starts_at,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims

TITLE_LEFT = 192.9
BELOW_TITLE = 36
SELLER_LEFT = 360
BAND_RIGHT = 475.1
# The first page has its foot in the middle of the paper, above a form for a payment by post.
FIRST_FOOT = (524, 536)
FIRST_NUMBER = 481.8
OTHER_FOOT = (812, 828)
OTHER_NUMBER = 476.6


class Band(NamedTuple):
    """The line with the amount to pay."""

    label: Text
    amount: Text


def find_title(page: Text) -> Text | None:
    """Finds the title in the middle of the top."""
    # Only the first page has the seller on the right of the title.
    end = SELLER_LEFT if page.page == 1 else inf
    title = page.within(left=TITLE_LEFT - 1, bottom=BELOW_TITLE, right=end)
    return title if is_text(title, LARGE) and starts_at(title, TITLE_LEFT) else None


def find_band(page: Text) -> Band | None:
    """Finds the amount to pay in large letters."""
    cells = page.within(top=BELOW_TITLE).cells
    large = [cell for cell in cells if is_text(cell, LARGE)]
    if len(large) != len(Band._fields):
        return None
    band = Band(*large)
    is_in_place = starts_at(band.label, LEFT) and ends_at(band.amount, BAND_RIGHT)
    is_one_line = band.label.bottom > band.amount.top
    return band if is_in_place and is_one_line else None


def find_page_number(page: Text) -> Text | None:
    """Finds a number such as "1/2"."""
    is_first = page.page == 1
    top, bottom = FIRST_FOOT if is_first else OTHER_FOOT
    left = FIRST_NUMBER if is_first else OTHER_NUMBER
    number = page.within(top=top, bottom=bottom, left=left - 1)
    is_in_place = is_text(number, TINY) and starts_at(number, left)
    return number if is_in_place and number.search("^[1-9][0-9]*/[1-9][0-9]*$") else None


def read_page_numbers(document: Document) -> None:
    """Claims the page numbers. If a page is missing or at a wrong place, nobody knows what is missing in the tables."""
    numbers = [find_page_number(page) for page in document.pages]
    count = len(numbers)
    for expected, number in enumerate(numbers, start=1):
        if number is None or number.text != f"{expected}/{count}":
            message = f"The page numbers do not tell that these are all {count} pages in their order"
            raise SchemaError(message)
    document.variable_text("page_numbers", *numbers)


def read_programs(claims: Claims, pages: Sequence[Text]) -> None:
    """Returns the name of the program at the bottom, which each page repeats."""
    names = [name for page in pages if (name := _find_program(page))]
    if names and claims.texts.is_prose(names[0]):
        first = names[0]
        claims.document.variable_text("program", first)
        for name in names[1:]:
            claims.repeat(name, first.text)


def _find_program(page: Text) -> Text | None:
    top, bottom = FIRST_FOOT if page.page == 1 else OTHER_FOOT
    name = page.within(top=top, bottom=bottom, right=TITLE_LEFT)
    return name if is_text(name, SMALL) and starts_at(name, LEFT) else None
