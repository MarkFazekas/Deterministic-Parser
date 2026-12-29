"""Splits each page into its title, its body and its footer. The title and the footer are the same on every page."""

from itertools import takewhile
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.linkedin.v0001.frame import (
    PARAGRAPH,
    TITLE_SIZE,
    is_below,
    is_near,
    is_text,
    split_paragraphs,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

    Lines = Sequence[Text]

TITLE_LEFT = 62.5
TITLE_LINE = 19.2
# It is far enough from the 21 points of the buyer and the 20.25 of the notes.
FOOTER_LEFT = 21.5
FOOTER_EDGE = 0.2
NUMBER_RIGHT = 590.5


class Sheet(NamedTuple):
    """A page."""

    title: Lines
    body: Text
    # The name and the address of the seller.
    address: Lines
    vat: Lines
    number: Text

    @property
    def footer_top(self) -> float:
        """The top edge of the footer, below which the body has no text."""
        lines = (*self.address, *self.vat, self.number)
        return min(line.top for line in lines)


def find_sheets(document: Document) -> list[Sheet]:
    """Splits all pages; it is an error if one has no title or not its own page number."""
    return [_split_page(page, len(document.pages)) for page in document.pages]


def _split_page(page: Text, count: int) -> Sheet:
    wording = f"Page {page.page} of {count}"
    title = split_paragraphs(page.lines, TITLE_LINE)[0] if page else ()
    are_titles = [is_text(line, TITLE_LEFT, TITLE_SIZE) for line in title]
    if not title or not all(are_titles):
        message = "A page has no title"
        raise SchemaError(message)
    number = page.lines[-1].cells[-1]
    if number.text != wording or not is_near(number.right, NUMBER_RIGHT):
        message = f'A page does not end with "{wording}"'
        raise SchemaError(message)
    address, vat = _find_footer(page, number)
    below = page.within(top=title[-1].bottom)
    sheet = Sheet(title, below, address, vat, number)
    return sheet._replace(body=below.within(bottom=sheet.footer_top))


def _find_footer(page: Text, number: Text) -> tuple[Lines, Lines]:
    """Finds the address and the VAT number. The last line of the VAT number stands beside the page number."""
    beside = page.lines[-1].leave_out(number)
    above = reversed(page.lines[:-1])
    lines = list(takewhile(_is_footer, above))
    lines.reverse()
    if _is_footer(beside):
        lines.append(beside)
    paragraphs = split_paragraphs(lines)
    vat = paragraphs.pop() if _is_footer(beside) else []
    address = paragraphs[-1] if paragraphs else []
    below = vat[0] if vat else number
    if address and is_below(address[-1], below, PARAGRAPH):
        return address, vat
    return (), vat


def _is_footer(line: Text) -> bool:
    return is_text(line, FOOTER_LEFT) and is_near(line.left, FOOTER_LEFT, FOOTER_EDGE)


def claim_repeated(document: Document, sheets: Sequence[Sheet]) -> None:
    """Claims the page numbers, and the titles and footers of the later pages if they are those of the first page.

    One that differs stays a leftover, because then it is not certain that the pages belong to the same invoice. One
    that is missing leaves nothing over, so it causes a warning.
    """
    document.variable_text("page_numbers", *(sheet.number for sheet in sheets))
    first = sheets[0]
    for sheet in sheets[1:]:
        _claim_same(document, first.title, sheet.title)
        _claim_same(document, first.address, sheet.address)
        _claim_same(document, first.vat, sheet.vat)


def _claim_same(document: Document, original: Lines, repeated: Lines) -> None:
    if original and not repeated:
        message = "A page has not the same footer as the first page."
        document.warn("repeated_text_missing", message, original[0])
    elif original:
        page = document.pages[repeated[0].page - 1]
        wording = " ".join(line.text for line in original)
        document.fixed_text(page.pick(repeated), wording)
