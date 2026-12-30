"""Splits every page into what it repeats and its content.

At the top are the title and the number of the document, and at the bottom the number of the page, a legal note and a
note of the billing service.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.billingo.footers import Footer, FooterStyle, find_footer
from deterministic_parser.schemas.invoice.billingo.geometry import SAME_DISTANCE, follows, is_text_from
from deterministic_parser.schemas.invoice.billingo.v0002.check import find_design
from deterministic_parser.schemas.invoice.billingo.v0002.frame import LEFT, TINY, TITLE_LEFT, Design

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines

TITLE_TO_NUMBER = 20.8
FOOTER_TOP = 780.9
FOOTER_TOLERANCE = 1.5
FOOTER_LINE = 8.4
NUMBER_TO_LEGAL = 7.9
# The note of the service starts a little lower than the page number.
NUMBER_TO_SERVICE = 3.9
SERVICE_RIGHT = 469.5
FOOTER = FooterStyle(
    size=TINY,
    left=LEFT,
    service_right=SERVICE_RIGHT,
    top=FOOTER_TOP,
    top_tolerance=FOOTER_TOLERANCE,
    number_to_legal=NUMBER_TO_LEGAL,
    number_to_service=NUMBER_TO_SERVICE,
    note_tolerance=SAME_DISTANCE,
    line=FOOTER_LINE,
)


class Page(NamedTuple):
    """The parts of a page."""

    design: Design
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


def split_page(page: Text) -> Page:
    """Finds the parts of a page by their places."""
    footer = find_footer(page, FOOTER)
    title = next(filter(find_design, page.lines), None)
    design = find_design(title) if title else None
    if footer is None or title is None or design is None:
        message = f"The title or the number of page {page.page} is missing"
        raise SchemaError(message)
    number = _find_number(page, title, design)
    head = (title, *number)
    return Page(
        design=design,
        title=title,
        number=number,
        body=page.within(top=head[-1].bottom, bottom=footer.top),
        footer=footer,
    )


def _find_number(page: Text, title: Text, design: Design) -> Lines:
    lines: list[Text] = []
    above, distance = title, TITLE_TO_NUMBER
    for line in page.within(top=title.bottom).lines:
        is_in_place = is_text_from(line, TITLE_LEFT, design.title_size)
        if not is_in_place or not follows(above, line, distance):
            break
        lines.append(line)
        above, distance = line, design.number_line
    return lines
