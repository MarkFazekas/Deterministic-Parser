"""Reads what stands below the tables of the post offices: sentences about the payment, and the name of the seller again."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import has_label_with_colon, warn_about_labels_in_sentences
from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    HEAD,
    HEAD_LINE,
    LEFT,
    SAME_SIZE,
    TABLE,
    follows,
    is_near,
    is_run,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.labels import GRAND_TOTAL, SENTENCE_LABELS
from deterministic_parser.schemas.invoice.postal_services.v0001.pages import join_lines
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims

SELLER_LEFT = 349.2
# From the last row of the tables to the first note. The sizes of the two notes differ.
TO_NOTES = 13.9
# From one line of the notes to the next: one with the large number starts higher.
NOTE_LINE = 12
SAME_LINE = 2
# From the last line of the notes, or of the tables, to the name of the seller.
TO_SELLER = 24
SAME_GAP = 1.8
# The top of the first note on a page without tables.
NOTES_TOP = 140
# The space above and below the body of a page.
MARGINS = (112, 107)


class Notes(NamedTuple):
    """The lines of the notes, and those with the name of the seller."""

    lines: Sequence[Text]
    seller: Sequence[Text]


def find_notes(before: Text | None, lines: Sequence[Text], pages: Sequence[Text]) -> Notes:
    """Finds both parts below the last line of the tables. Without tables, the notes have a place of their own."""
    notes = [line for line in lines if is_near(line.left, LEFT)]
    seller = lines[len(notes) :]
    is_seller = all(starts_at(line, SELLER_LEFT, HEAD) for line in seller)
    if not is_seller or not is_run(seller, HEAD_LINE) or not _are_even(notes):
        return Notes((), ())
    # The first line has the distance of a note, or that of the name if there is no note.
    distance = TO_NOTES if notes else TO_SELLER
    if not _starts_well(before, lines, pages, distance):
        return Notes((), ())
    is_below = not notes or _is_below(notes[-1], seller)
    return Notes(notes, seller if is_below else ())


def _is_below(note: Text, seller: Sequence[Text]) -> bool:
    return not seller or follows(note, seller[0], TO_SELLER, SAME_GAP)


def _starts_well(
    before: Text | None,
    lines: Sequence[Text],
    pages: Sequence[Text],
    distance: float,
) -> bool:
    if not lines:
        return True
    if before is None:
        return is_near(lines[0].top, NOTES_TOP, SAME_LINE)
    if follows(before, lines[0], distance, SAME_GAP):
        return True
    flow = TextFlow.between(pages, MARGINS)
    is_next = lines[0].page != before.page
    return is_next and flow.can_start(before, lines, distance)


def _are_even(lines: Sequence[Text]) -> bool:
    pairs = pairwise(lines)
    return all(follows(*pair, NOTE_LINE, SAME_LINE) for pair in pairs)


def read_notes(claims: Claims, notes: Notes, pages: Sequence[Text]) -> None:
    """Returns the notes as text, and compares the name of the seller with the one at the top."""
    if notes.lines and _are_sentences(claims, notes.lines, pages):
        claims.document.variable_text("payment_notes", *notes.lines)
        warn_about_labels_in_sentences(claims.document, notes.lines, SENTENCE_LABELS)
        claims.warn_about_stamps(notes.lines)
    name = join_lines(notes.seller)
    if name and name == claims.squash("seller_name"):
        for line in notes.seller:
            claims.document.fixed_text(line, line.text)
        claims.found["seller_name_again"] = name


def _has_label(lines: Sequence[Text]) -> bool:
    """Tells whether one of the lines has the total, or another clear label with a colon."""
    if any(line.find_words(GRAND_TOTAL, any_case=True) for line in lines):
        return True
    return has_label_with_colon(lines, SENTENCE_LABELS)


def _are_sentences(claims: Claims, lines: Sequence[Text], pages: Sequence[Text]) -> bool:
    """Tells whether the notes are plain text, in which only the number of the invoice can be larger."""
    # The larger number makes a line two texts of one cell.
    has_gap = any(len(line.cells) > 1 for line in lines)
    if has_gap or _has_label(lines):
        return False
    large = [line for line in lines if not is_text(line, TABLE)]
    if not large:
        return True
    # The number can be broken over two lines.
    signs = map(re.escape, claims.squash("invoice_number"))
    text = pages[large[0].page - 1].pick(large)
    number = text.search(r"\s*".join(signs))
    if not number or not is_near(number.size, HEAD, SAME_SIZE):
        return False
    others = text.leave_out(number)
    return all(is_text(cell, TABLE) for cell in others.cells)
