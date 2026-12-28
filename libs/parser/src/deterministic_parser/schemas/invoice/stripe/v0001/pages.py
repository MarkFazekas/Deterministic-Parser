"""Reads what is at the bottom of every page: its number, and a line that repeats the number and the headline."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.stripe.v0001.frame import SMALL, SMALL_LINE, squash

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame

# Between the number and the headline in the footer.
SEPARATOR = " \N{MIDDLE DOT} "
# In units of the usual font size, from the top of one line to the top of the next.
FOOTER_LINE = 1.25
# From the last line of the small print to the footer.
NOTICE_DISTANCE = 2.68
# The footer starts at the top of the number of the page, but its letters may be a little higher.
RAISED = 0.3


class Page(NamedTuple):
    """The parts of a page."""

    body: Text
    footer: Sequence[Text]
    number: Text


def split_pages(frame: Frame, pages: Sequence[Text]) -> list[Page]:
    """Splits every page at its number, which must be right."""
    return [_split_page(frame, page, len(pages)) for page in pages]


def read_page_numbers(document: Document, pages: Sequence[Page]) -> None:
    """Reads the numbers of all pages."""
    document.variable_text("page_numbers", *(page.number for page in pages))


def repeat_top(number: str | None, headline: str) -> str:
    """Returns what the footer has to say: the number, where there is one, and the headline."""
    return SEPARATOR.join(filter(None, (number, headline)))


def read_footers(document: Document, frame: Frame, pages: Sequence[Page], expected: str) -> None:
    """Reads the footer, if it says what is expected. It is returned once, although every page repeats it."""
    first, *others = pages
    if not _has_text(frame, first.footer, expected):
        return
    document.variable_text("page_footer", document.pages[0].pick(first.footer))
    repeated = [page.footer for page in others if _has_text(frame, page.footer, expected)]
    for footer in repeated:
        for line in footer:
            document.fixed_text(line, line.text)


def read_notice(document: Document, frame: Frame, page: Page) -> Page:
    """Reads the small print above the footer, and returns the page without it."""
    notice: list[Text] = []
    below, distance = page.number, NOTICE_DISTANCE
    lines = page.body.lines
    for line in reversed(lines):
        is_near = frame.follows(line, below, distance)
        if not is_near or not frame.is_text(line, SMALL):
            break
        notice.insert(0, line)
        below = line
        distance = SMALL_LINE
    document.data.read("subscription_notice", *notice)
    rest = [other for other in lines if other not in notice]
    return page._replace(body=page.body.pick(rest))


def _split_page(frame: Frame, page: Text, count: int) -> Page:
    wanted = f"Page {page.page} of {count}"
    ends = [line.cells[-1] for line in page.lines]
    wanted_ends = [end for end in ends if end.text == wanted]
    numbers = [end for end in wanted_ends if _is_number(frame, end)]
    if not numbers:
        message = f"The number of page {page.page} is missing"
        raise SchemaError(message)
    number = numbers[-1]
    top = number.top - frame.scale(RAISED)
    footer = page.within(top=top, right=number.left)
    return Page(page.within(bottom=top), footer.lines, number)


def _is_number(frame: Frame, number: Text) -> bool:
    is_at_the_end = frame.is_same(number.right, frame.right)
    return is_at_the_end and frame.has_size(number, SMALL)


def _has_text(frame: Frame, footer: Sequence[Text], expected: str) -> bool:
    """Tells whether the footer has this text, which may need several lines."""
    if not all(frame.is_text(line, SMALL) for line in footer):
        return False
    text = "".join(line.text for line in footer)
    is_expected = bool(text) and squash(text) == squash(expected)
    return is_expected and frame.is_block(footer, FOOTER_LINE)
