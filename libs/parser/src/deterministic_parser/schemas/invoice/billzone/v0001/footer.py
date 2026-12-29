"""Finds the footer of each page, and reads what stands in it.

In the middle it repeats the name, the address, the website and the bank of the seller. That proves what the lines at
the top of the first page are, which have no labels there.
"""

import re
from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001.labels import ISSUER, PROVIDER
from deterministic_parser.schemas.invoice.billzone.v0001.parsing import parse_website
from deterministic_parser.schemas.invoice.billzone.v0001.places import (
    FOOTER,
    TABLE,
    TINY,
    is_near,
    is_text,
    is_text_from,
    squash,
    take_block,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billzone.v0001.places import Distance, Lines
    from deterministic_parser.schemas.invoice.billzone.v0001.reader import Reader

# From the top of the page to the line above the footer.
FOOTER_TOP = 767.6
LEFT = 18.75
MIDDLE = 298.6
MIDDLE_TOLERANCE = 0.8
FIRST_LINE = 772.9
LINE = (9, 10.5)
SAME_TOP = 1
# The upper and the lower edges of the rows at the left.
PROVIDER_ROW = (771, 783)
ISSUER_ROW = (792, 804)
NUMBER_ROW = (814, 823)
LAST_WORD = r"(?<=\s)\S+$"
NUMBER = r"[0-9]+(?:\.[0-9]+){2,3}"
# Two parts without a label, and two with one.
BANK = re.compile(r"(?P<plain>(?:[^;:]+;\s?){0,2})(?:IBAN: (?P<iban>[^;:]+);\s?)?(?:SWIFT: (?P<swift>[^;:]+);)?")


class Bank(NamedTuple):
    """The parts of the line of the bank."""

    # The name of the bank and the number of the account, or one of them.
    plain: Sequence[str]
    iban: str | None
    swift: str | None


class Page(NamedTuple):
    """The parts of a page."""

    body: Text
    # The column at the left of the footer.
    left: Text
    # The lines in the middle of the footer.
    middle: Lines


def split_page(page: Text) -> Page:
    """Splits a page at its footer."""
    footer = page.within(top=FOOTER_TOP)
    cells = [cell for cell in footer.cells if _is_middle(cell)]
    top = cells[0].top if cells else 0
    middle = take_block(cells, LINE) if is_near(top, FIRST_LINE, SAME_TOP) else ()
    edges = [cell.left for cell in middle]
    left = footer.take_column(right=min(edges, default=inf))
    return Page(page.within(bottom=FOOTER_TOP), left, middle)


class LeftColumn(NamedTuple):
    """The parts of the column at the left. All but the label of the issuer can be missing."""

    provider: Text
    # The name of the billing service behind its label.
    site: Text | None
    issuer: Text
    number: Text


def read_left_columns(reader: Reader, pages: Sequence[Page]) -> None:
    """Reads the labels of the columns, and once the name of the billing service and the number at the end."""
    document = reader.document
    first, *others = [_split_left(page.left) for page in pages]
    for each in (first, *others):
        reader.claim(each.issuer, ISSUER)
        if each.site:
            reader.claim(each.provider, PROVIDER)
    document.data.read("service_provider", first.site)
    is_in_place = is_text_from(first.number, LEFT, TINY)
    if is_in_place and re.fullmatch(NUMBER, first.number.text):
        document.variable_text("footer_number", first.number)
        repeat(reader, [first.number], [column.number for column in others])
    if first.site:
        repeat(reader, [first.site], [column.site for column in others])


def repeat(reader: Reader, first: Lines, others: Sequence[Text | None]) -> None:
    """Claims what later pages repeat from the first one, as far as it is exactly the same."""
    texts = {line.text for line in first}
    for other in others:
        if other and other.text in texts:
            reader.document.fixed_text(other, other.text)


def parse_bank(lines: Lines) -> Bank | None:
    """Understands the line of the bank, which can be broken at its gaps."""
    match = BANK.fullmatch(" ".join(line.text for line in lines))
    if match is None:
        return None
    parts = [part.strip() for part in match["plain"].split(";")]
    plain = list(filter(None, parts))
    return Bank(plain, match["iban"], match["swift"])


def take_expected(lines: Lines, expected: Sequence[str]) -> Lines | None:
    """Returns the lines below some expected texts, or nothing if the lines do not start with exactly these."""
    rest = list(lines)
    for text in expected:
        wanted = squash([text])
        found = ""
        while rest and len(found) < len(wanted):
            found += squash([rest.pop(0).text])
        if found != wanted:
            return None
    return rest


def _split_left(column: Text) -> LeftColumn:
    provider = _take_row(column, PROVIDER_ROW)
    issuer = _take_row(column, ISSUER_ROW)
    number = _take_row(column, NUMBER_ROW)
    site = provider.search(LAST_WORD)
    is_site = site is not None and is_text(site, TABLE)
    if site is None or not is_site or not parse_website(site.text):
        return LeftColumn(provider, None, issuer, number)
    return LeftColumn(provider.leave_out(site), site, issuer, number)


def _take_row(column: Text, edges: Distance) -> Text:
    top, bottom = edges
    return column.within(top=top, bottom=bottom)


def _is_middle(cell: Text) -> bool:
    middle = (cell.left + cell.right) / 2
    return is_text(cell, FOOTER) and is_near(middle, MIDDLE, MIDDLE_TOLERANCE)


def repeat_middle(reader: Reader, pages: Sequence[Page]) -> None:
    """Claims the middle of every footer, if it is the same as on the first page."""
    texts = [line.text for line in pages[0].middle]
    for page in pages:
        if [line.text for line in page.middle] == texts:
            for line in page.middle:
                reader.document.fixed_text(line, line.text)
