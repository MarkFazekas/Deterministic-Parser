"""Reads what is on every page: the number of the page, and the details of the seller above it."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.digistore24.v0001.frame import (
    CONTENT_WIDTH,
    LINE,
    PAGE_NUMBER,
    PAGE_NUMBER_END,
    PAGE_TOPS,
    SMALL,
    find_page_numbers,
    is_near,
)
from deterministic_parser.schemas.invoice.digistore24.v0001.labels import has_label
from deterministic_parser.schemas.text_flow import Body, TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.digistore24.v0001.frame import Frame

# In units of the usual font size, up to the number of the page.
FOOTER_DISTANCE = 8.88
# The other text ends above this, whether there are details of the seller or not.
BODY_DISTANCE = 10.3
# The lines are centred, so the space on both sides differs by no more than this.
SAME_MARGINS = 0.6
FOOTER_LINES = (LINE * SMALL, 2 * LINE * SMALL)


class Page(NamedTuple):
    """The parts of a page."""

    lines: Sequence[Text]
    footer: Sequence[Text]
    number: Text

    @property
    def footer_texts(self) -> list[str]:
        """The wording of the footer."""
        return [line.text for line in self.footer]


class PageText(NamedTuple):
    """The other lines of all pages, and where they can go on at the next page."""

    lines: Sequence[Text]
    flow: TextFlow


def read_furniture(document: Document, frame: Frame) -> PageText:
    """Reads the numbers of the pages and the details of the seller, and returns what is left."""
    count = len(document.pages)
    pages = [_split_page(frame, page, count) for page in document.pages]
    numbers = [page.number for page in pages]
    document.variable_text("page_numbers", *numbers)
    first, *others = pages
    document.data.read("seller_details", *first.footer)
    for other in others:
        _read_repeated_footer(document, other, first)
    lines = [line for part in pages for line in part.lines]
    return PageText(lines, _measure_flow(frame, numbers))


def _measure_flow(frame: Frame, numbers: Sequence[Text]) -> TextFlow:
    """Measures the space above the number of each page."""
    top = min(PAGE_TOPS) * frame.unit
    distance = BODY_DISTANCE * frame.unit
    bodies = {}
    for number in numbers:
        bodies[number.page] = Body(top, number.top - distance)
    return TextFlow(bodies)


def _read_repeated_footer(document: Document, page: Page, first: Page) -> None:
    """Claims the details of the seller on a later page, if they are the same."""
    if page.footer_texts == first.footer_texts:
        for line in page.footer:
            document.fixed_text(line, line.text)


def _split_page(frame: Frame, page: Text, count: int) -> Page:
    wanted = (str(page.page), str(count))
    numbers = [number for number in find_page_numbers(page) if _is_number(frame, number, wanted)]
    if not numbers:
        message = f"The number of page {page.page} is missing"
        raise SchemaError(message)
    number = numbers[0]
    above = page.within(bottom=number.top).lines
    footer = _find_footer(frame, above, number)
    lines = [line for line in above if line not in footer]
    return Page(lines, footer, number)


def _is_number(frame: Frame, number: Text, wanted: tuple[str, str]) -> bool:
    match = PAGE_NUMBER.fullmatch(number.text)
    if match is None or match.group("number", "count") != wanted:
        return False
    is_at_the_end = frame.is_same(number.right, frame.place(PAGE_NUMBER_END))
    return is_at_the_end and frame.has_size(number, SMALL)


def _find_footer(frame: Frame, lines: Sequence[Text], number: Text) -> list[Text]:
    """Finds the small centred lines, which always start at the same distance from the number of the page."""
    footer: list[Text] = []
    for line in lines:
        if footer:
            distance = frame.measure(footer[-1], line)
            is_expected = is_near(distance, FOOTER_LINES)
        else:
            distance = frame.measure(line, number)
            is_expected = is_near(distance, (FOOTER_DISTANCE,))
        if is_expected and _is_centred(frame, line) and not has_label(line):
            footer.append(line)
    return footer


def _is_centred(frame: Frame, line: Text) -> bool:
    if not frame.is_single(line, SMALL):
        return False
    before = line.left - frame.left
    after = frame.place(CONTENT_WIDTH) - line.right
    return abs(before - after) <= SAME_MARGINS * frame.unit
