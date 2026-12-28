"""Reads the end of each page: a text about the payment, and the number of the page. Old invoices have neither."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.browser import find_browser_lines
from deterministic_parser.schemas.invoice.elopage.v0001.frame import HUGE, RIGHT, USUAL, Zone

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame

PAGE_NUMBER = Zone((300, 510), HUGE, (None, RIGHT))
NOTICE = Zone((-5, 510), USUAL, (1.8, None))
# From the top of the last line of the notice to that of the page number.
SHORTEST = 18.5
LONGEST = 21


class Page(NamedTuple):
    """The lines of a page, and those of its end apart from them."""

    text: Text
    lines: Sequence[Text]
    notice: Sequence[Text] = ()
    number: Text | None = None

    @property
    def wording(self) -> str:
        """The text of the notice."""
        return "\n".join(line.text for line in self.notice)


def split_pages(document: Document, frame: Frame) -> list[Page]:
    """Takes the end of each page apart, and leaves out what a browser has added.

    The page numbers of the layout look like those of a browser, so a browser is looked for only if they are not at
    the end of the pages.
    """
    texts: Sequence[Text] = document.pages
    count = len(texts)
    pages = [_split_page(frame, text, count) for text in texts]
    if any(page.number for page in pages):
        return pages
    browser_lines = find_browser_lines(texts)
    browser_lines.claim(document, left=frame.left, right=frame.place(RIGHT))
    return [_split_page(frame, browser_lines.leave_out(text), count) for text in texts]


def read_ends(document: Document, pages: Sequence[Page]) -> None:
    """Reads the notice, once if it is the same on every page, and the numbers of the pages."""
    first, *others = pages
    document.variable_text("payment_notice", *first.notice)
    for page in others:
        if page.wording != first.wording:
            document.variable_text("payment_notice", *page.notice)
            continue
        for line in page.notice:
            document.fixed_text(line, line.text)
    numbers = [end.number for end in pages]
    document.variable_text("page_numbers", *numbers)


def _split_page(frame: Frame, page: Text, page_count: int) -> Page:
    """Takes the end of a page apart, if the page has its right number there."""
    lines = page.lines
    numbers = frame.take(lines[-1:], PAGE_NUMBER)
    pattern = rf"[^\W\d_]+ {page.page} / {page_count}"
    if not numbers or not re.fullmatch(pattern, numbers[0].text):
        return Page(page, lines)
    number = numbers[0]
    notice = _find_notice(frame, lines[:-1], number)
    tops = {line.top for line in (*notice, number)}
    rest = [line for line in lines if line.top not in tops]
    return Page(page, rest, notice, number)


def _find_notice(frame: Frame, lines: Sequence[Text], number: Text) -> Sequence[Text]:
    """Finds the lines above the page number, which stand a little to the right of the other texts."""
    for block in frame.find_blocks(lines, NOTICE)[-1:]:
        if frame.is_distance(block.last_top, number.top, SHORTEST, LONGEST):
            return block.lines
    return ()
