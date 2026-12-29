"""Finds and reads the two lines at the bottom of every page.

They have a security mark, a letter in a box, the number of the page and the printing program. In all originals the
number of pages is hidden text, so only the samples show it.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import labels
from deterministic_parser.schemas.invoice.alza.v0001.codes import convert
from deterministic_parser.schemas.invoice.alza.v0001.frame import (
    SMALL,
    USUAL,
    is_near,
    is_text_around,
    is_text_from,
    is_text_to,
)
from deterministic_parser.schemas.invoice.alza.v0001.reader import split_entry

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader

FOOTER_TOP = 799
FIRST_LINE = 803.8
SECOND_LINE = 815
MARK_LEFT = 19.2
LETTER_MIDDLE = 228.4
PAGE_MIDDLE = 297.7
PROGRAM_RIGHT = 573.6
SIZES = (USUAL, SMALL)
LETTER_SIZE = 6.9
MARK = convert("(?=.*[0-9])[0-9A-Za-z]{6,40}")
LEADING_WORDS = "^[^0-9]+"
DIGITS = "[0-9]+"
TIME = r"^\S.* [0-9]{1,2}[.][0-9]{1,2}[.][0-9]{4} [0-9]{1,2}(?::[0-9]{2}){2}$"


class Footer(NamedTuple):
    """The parts of the lines. Those that are missing are empty."""

    mark_label: Text
    mark: Text
    letter: Text
    page_number: Text
    page_count: Text
    program: Text

    def list_labels(self) -> Iterator[Text]:
        """Lists every text that may be a label."""
        yield self.mark_label
        for text in (self.page_number, self.page_count, self.program):
            words = text.search(LEADING_WORDS)
            if words:
                yield words

    def pair_repeated(self, other: Footer) -> Iterator[tuple[Text, Text]]:
        """Pairs the parts that every page repeats, as far as another page has them."""
        pairs = (
            (self.mark_label, other.mark_label),
            (self.mark, other.mark),
            (self.letter, other.letter),
            (self.program, other.program),
        )
        return ((before, after) for before, after in pairs if after)


def find_footer(page: Text) -> Footer:
    """Finds the parts by their places."""
    area = page.within(top=FOOTER_TOP)
    first = _pick(area, lambda cell: is_near(cell.top, FIRST_LINE))
    second = _pick(area, lambda cell: is_near(cell.top, SECOND_LINE))
    return Footer(
        mark_label=_pick(first, lambda cell: is_text_from(cell, MARK_LEFT, *SIZES)),
        mark=_pick(second, lambda cell: is_text_from(cell, MARK_LEFT, *SIZES)),
        letter=_pick(first, lambda cell: is_text_around(cell, LETTER_MIDDLE, LETTER_SIZE)),
        page_number=_pick(first, lambda cell: is_text_around(cell, PAGE_MIDDLE, *SIZES)),
        page_count=_pick(second, lambda cell: is_text_around(cell, PAGE_MIDDLE, *SIZES)),
        program=_pick(first, lambda cell: is_text_to(cell, PROGRAM_RIGHT, *SIZES)),
    )


def _pick(line: Text, is_wanted: Callable[[Text], bool]) -> Text:
    return line.pick(filter(is_wanted, line.cells))


def read_footers(reader: Reader, footers: Sequence[Footer]) -> None:
    """Reads the parts of the first page, and claims what the others repeat."""
    first, *others = footers
    document = reader.document
    if reader.claim(first.mark_label, labels.SECURITY_MARK) and first.mark:
        document.data.read("security_mark", first.mark, convert=MARK)
    document.variable_text("page_numbers", *_read_page_numbers(reader, footers))
    if first.letter.search("^[A-Z]$"):
        document.variable_text("boxed_letter", first.letter)
    _read_program(reader, first.program)
    for other in others:
        for before, after in first.pair_repeated(other):
            reader.repeat(before, after)


def check_last_page(reader: Reader, footers: Sequence[Footer], *, has_terms: bool) -> None:
    """Warns if nothing shows that the last page is there: neither the number of pages nor the terms, which end it."""
    if not has_terms and not any(footer.page_count for footer in footers):
        message = "The number of pages cannot be seen and the terms are missing, so a page may be lost."
        reader.document.warn("last_page_unknown", message)


def _read_page_numbers(reader: Reader, footers: Sequence[Footer]) -> Iterator[Text]:
    """Claims the words around each page number and the number of pages, and returns the numbers that are right."""
    for page, footer in enumerate(footers, start=1):
        text, digits = footer.page_number, footer.page_number.search(DIGITS)
        _read_page_count(reader, footer.page_count, len(footers))
        words = text.search(LEADING_WORDS)
        if not digits or not words or digits.text != str(page):
            continue
        rest = text.leave_out(digits).leave_out(words)
        is_page = reader.claim(words, labels.PAGE)
        if is_page and reader.claim(rest, labels.PAGE_OF):
            yield digits


def _read_page_count(reader: Reader, text: Text, pages: int) -> None:
    words = text.search(LEADING_WORDS)
    count = text.leave_out(words) if words else None
    if not words or not count or count.text != str(pages):
        return
    if reader.claim(words, labels.PAGE_COUNT):
        reader.document.fixed_text(count, str(pages))


def _read_program(reader: Reader, text: Text) -> None:
    entry = split_entry(text) if text else None
    if not entry or not entry.printed.search(TIME):
        return
    if reader.claim(entry.label, labels.PRINTED_BY):
        reader.document.variable_text("printed_by", entry.printed)
