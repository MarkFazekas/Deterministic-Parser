"""Splits every page into what it repeats and its content.

At the top are the title and the number of the document, and at the bottom the number of the page, a legal note and a
note of the billing service.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.billingo.footers import Footer, FooterStyle, find_footer
from deterministic_parser.schemas.invoice.billingo.geometry import SAME_EDGE, follows, is_near, is_text
from deterministic_parser.schemas.invoice.billingo.v0001.check import is_title
from deterministic_parser.schemas.invoice.billingo.v0001.frame import LEFT, SMALL, TITLE_LEFT
from deterministic_parser.schemas.text_flow import Body, TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines

NUMBER_SIZE = 25.2
TITLE_TO_NUMBER = 20.9
NUMBER_LINE = 30
# From the top of the last line of the number to the first text of the content on a later page.
NUMBER_TO_CONTENT = 52.3
FOOTER_TOP = 772.2
FOOTER_TOLERANCE = 1.5
FOOTER_LINE = 8.3
NUMBER_TO_LEGAL = FOOTER_LINE
# The note of the service starts a little lower than the page number.
NUMBER_TO_SERVICE = 2.2
SERVICE_RIGHT = 469.5
# The lowest line of a full page ends above this edge.
CONTENT_END = 745
FOOTER = FooterStyle(
    size=SMALL,
    left=LEFT,
    service_right=SERVICE_RIGHT,
    top=FOOTER_TOP,
    top_tolerance=FOOTER_TOLERANCE,
    number_to_legal=NUMBER_TO_LEGAL,
    number_to_service=NUMBER_TO_SERVICE,
    note_tolerance=SAME_EDGE,
    line=FOOTER_LINE,
)


class Page(NamedTuple):
    """The parts of a page."""

    title: Text
    # Those of the number of the document, which can be long.
    number: Lines
    # What stands between the number and the footer.
    body: Text
    footer: Footer

    @property
    def head(self) -> Lines:
        """What every page repeats at its top."""
        return (self.title, *self.number)

    def measure_body(self) -> Body:
        """Measures the space for the content on a later page."""
        above = self.title.top + TITLE_TO_NUMBER
        if self.number:
            above = self.number[-1].top
        return Body(above + NUMBER_TO_CONTENT, CONTENT_END)


def split_page(page: Text) -> Page:
    """Finds the parts of a page by their places."""
    footer = find_footer(page, FOOTER)
    title = next(filter(is_title, page.lines), None)
    if footer is None or title is None:
        message = f"The title or the number of page {page.page} is missing"
        raise SchemaError(message)
    number = _find_number(page, title)
    head = (title, *number)
    return Page(
        title=title,
        number=number,
        body=page.within(top=head[-1].bottom, bottom=footer.top),
        footer=footer,
    )


def measure_flow(pages: Sequence[Page]) -> TextFlow:
    """Measures the space for a text that goes on at the next page."""
    bodies = [page.measure_body() for page in pages]
    return TextFlow(dict(enumerate(bodies, start=1)))


def _find_number(page: Text, title: Text) -> Lines:
    lines: list[Text] = []
    above, distance = title, TITLE_TO_NUMBER
    for line in page.within(top=title.bottom).lines:
        is_in_place = is_text(line, NUMBER_SIZE) and is_near(line.left, TITLE_LEFT)
        if not is_in_place or not follows(above, line, distance):
            break
        lines.append(line)
        above, distance = line, NUMBER_LINE
    return lines
