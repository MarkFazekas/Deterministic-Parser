"""Splits every page into what it repeats and its content.

At the top are the title and the number of the document, and at the bottom the number of the page, a legal note and a
note of the billing service.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.billingo.footers import Footer, FooterStyle, find_footer
from deterministic_parser.schemas.invoice.billingo.geometry import SAME_EDGE, follows, is_text_from
from deterministic_parser.schemas.invoice.billingo.v0003.check import is_title
from deterministic_parser.schemas.invoice.billingo.v0003.frame import LEFT, TINY, TITLE_SIZE
from deterministic_parser.schemas.text_flow import Body, TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines

# Also between two lines of the number.
TITLE_TO_NUMBER = 16.9
# To the first line of a text that goes on on a later page. The head has a least height, which has space for one line.
TITLE_TO_CONTENT = 57
NUMBER_TO_CONTENT = 31.5
FOOTER_TOP = 780.5
FOOTER_LINE = 8.4
NUMBER_TO_LEGAL = 7.9
# The note of the service starts a little lower than the page number.
NUMBER_TO_SERVICE = 3.3
SERVICE_RIGHT = 478.2
# The lowest line of a full page ends above this edge.
CONTENT_END = 760
FOOTER = FooterStyle(
    size=TINY,
    left=LEFT,
    service_right=SERVICE_RIGHT,
    top=FOOTER_TOP,
    top_tolerance=SAME_EDGE,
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
        top = self.title.top + TITLE_TO_CONTENT
        if self.number:
            top = max(top, self.number[-1].top + NUMBER_TO_CONTENT)
        return Body(top, CONTENT_END)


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
    above = title
    for line in page.within(top=title.bottom).lines:
        is_text_line = is_text_from(line, title.left, TITLE_SIZE)
        if not is_text_line or not follows(above, line, TITLE_TO_NUMBER):
            break
        lines.append(line)
        above = line
    return lines
