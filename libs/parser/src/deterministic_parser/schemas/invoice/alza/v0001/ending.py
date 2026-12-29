"""Reads what stands below the totals: a sentence about the payment, codes, notes, offers, an advertisement and terms.

Each part is optional. A part is told by its place, its size and its form, and the parts follow each other in one order.
What stands at any other place is left over with everything below it.
"""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import labels, messages
from deterministic_parser.schemas.invoice.alza.v0001.blocks import read_blocks
from deterministic_parser.schemas.invoice.alza.v0001.frame import (
    LEFT,
    LINE,
    SMALL,
    TITLES,
    are_following,
    are_texts_from,
    follows,
    is_text_around,
    is_text_to,
)
from deterministic_parser.schemas.invoice.alza.v0001.offers import PAGE_MIDDLE, read_offers
from deterministic_parser.schemas.invoice.alza.v0001.places import Place
from deterministic_parser.schemas.invoice.alza.v0001.reader import has_label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.alza.v0001.totals import Totals

PAYMENT_RIGHT = 576.2
# From the sum, or from the last line of the VAT summary if that is lower, down to the sentence about the payment. The
# parts below have the same places without it.
SUM_TO_PAYMENT = 95.8
RATE_TO_PAYMENT = 17.1
# From the last line of the codes, or from the place of the sentence about the payment if there are none.
CODES_TO_NOTE = 59.5
PAYMENT_TO_NOTE = 90.9
NOTE_LINE = 14.3
CODES_TO_SIGNATURE = 110.7
PAYMENT_TO_SIGNATURE = 142.7
SIGNATURE_MIDDLE = 119.3
ADVERTISEMENT_TITLE = 5.9
ADVERTISEMENT_MIDDLE = 293
ADVERTISEMENT_LINE = (9.3, 10.5)
PARAGRAPH = (22.5, 22.5)
# The smallest distance between the terms and the part above them.
TO_TERMS = 17
HIGHEST_TERMS = 19


class Rest(NamedTuple):
    """The last line that is read, and all lines below it."""

    above: Text
    lines: Lines

    @property
    def first(self) -> Lines:
        """The next line, if there is one."""
        return self.lines[:1]

    def behind(self, count: int) -> Rest:
        """Returns what is left if more lines are read."""
        last = self.lines[count - 1]
        return Rest(last, self.lines[count:])


def read_ending(reader: Reader, totals: Totals) -> bool:
    """Reads the parts from top to bottom, and tells whether the terms are there, which are the last one."""
    last = totals.last_line
    below_sum = totals.gross.label.top + SUM_TO_PAYMENT
    payment = Place(last.page, max(below_sum, last.top + RATE_TO_PAYMENT))
    rest = _read_payment(reader, Rest(last, totals.rest), payment)
    block, lines = read_blocks(reader, rest.lines, payment)
    if block:
        rest = Rest(block, lines)
        places = (Place.below(block, CODES_TO_NOTE), Place.below(block, CODES_TO_SIGNATURE))
    else:
        places = (payment.moved(PAYMENT_TO_NOTE), payment.moved(PAYMENT_TO_SIGNATURE))
    rest = _read_note(reader, rest, *places)
    rest = Rest(*read_offers(reader, *rest))
    has_terms = _read_terms(reader, _read_advertisement(reader, rest))
    reader.warn_about_messages()
    return has_terms


def _read_payment(reader: Reader, rest: Rest, place: Place) -> Rest:
    """Reads the sentence about the payment."""
    if not place.fits(rest.first):
        return rest
    if is_text_to(rest.first[0], PAYMENT_RIGHT, TITLES[0]):
        reader.read_message("payment_note", rest.first, messages.PAYMENT_NOTE)
        return rest.behind(1)
    return rest


def _read_note(reader: Reader, rest: Rest, place: Place, signature: Place) -> Rest:
    """Reads the note, or the line for the signature."""
    note = _take_note(rest.lines, place)
    if note:
        reader.read_message("note", note, messages.NOTE)
        return rest.behind(len(note))
    if not signature.fits(rest.first):
        return rest
    if is_text_around(rest.first[0], SIGNATURE_MIDDLE):
        reader.claim(rest.first[0], labels.SIGNATURE)
        return rest.behind(1)
    return rest


def _take_note(lines: Lines, place: Place) -> Lines:
    """Takes one or two sentences. The lines of the terms are nearer to each other."""
    first = lines[:1]
    is_note = place.fits(first) and are_texts_from(first, LEFT)
    if not is_note or _is_paragraph(lines):
        return ()
    second = lines[1:2]
    below = Place.below(first[0], NOTE_LINE)
    is_second = below.fits(second) and are_texts_from(second, LEFT)
    if not is_second or _is_paragraph(lines[1:]):
        return first
    return lines[:2]


def _is_paragraph(lines: Lines) -> bool:
    """Tells whether the first two lines are as near to each other as those of the terms."""
    pair = lines[:2]
    return len(pair) > 1 and are_following(pair, LINE)


def _read_advertisement(reader: Reader, rest: Rest) -> Rest:
    """Reads a tiny title with the lines below it, which stand in the middle of the page."""
    lines = rest.lines
    if not lines or not is_text_around(lines[0], PAGE_MIDDLE, ADVERTISEMENT_TITLE):
        return rest
    count = 1
    for before, after in pairwise(lines):
        is_in_middle = is_text_around(after, ADVERTISEMENT_MIDDLE, SMALL)
        if not is_in_middle or not follows(before, after, ADVERTISEMENT_LINE):
            break
        count += 1
    if count == 1:
        return rest
    reader.document.variable_text("advertisement", *lines[:count])
    labels.STATUS.warn_about_prose(reader.document, lines[:count])
    return rest.behind(count)


def _read_terms(reader: Reader, rest: Rest) -> bool:
    """Reads the terms, if they are all that is left. They stay on one page."""
    above, lines = rest
    if not lines or not _has_space(above, lines[0]):
        return False
    are_terms = are_texts_from(lines, LEFT) and are_following(lines, LINE, PARAGRAPH)
    if not are_terms or has_label(lines, labels.CLEAR_LABELS):
        return False
    reader.document.variable_text("terms", *lines)
    if len(lines) == 1:
        # A single line is no usual text of terms.
        reader.check_messages(lines, messages.TERMS)
    else:
        labels.STATUS.warn_about_prose(reader.document, lines)
    return True


def _has_space(above: Text, first: Text) -> bool:
    """Tells whether the terms can start here: apart from the part above them, or on the next page."""
    if first.page == above.page:
        return first.top - above.top >= TO_TERMS
    return first.page == above.page + 1 and first.top >= HIGHEST_TERMS
