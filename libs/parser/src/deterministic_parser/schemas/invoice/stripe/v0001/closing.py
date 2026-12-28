"""Reads what is below the totals: notes, a sentence about the tax, bank details and the payments."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.stripe.v0001.amounts import drop_code
from deterministic_parser.schemas.invoice.stripe.v0001.bank import find_bank, read_bank
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE, MEDIUM, PAGE_TOP, SMALL
from deterministic_parser.schemas.invoice.stripe.v0001.labelled_lines import starts_with_label, warn_about
from deterministic_parser.schemas.invoice.stripe.v0001.labels import PAYMENT_HISTORY
from deterministic_parser.schemas.invoice.stripe.v0001.payments import PaymentReader, Receipt
from deterministic_parser.schemas.text_flow import Body, TextFlow

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.stripe.v0001.totals import Totals

    # What is printed, by the names of the fields.
    Printed = Mapping[str, str]

# In units of the usual font size, from the top of one line to the top of the next.
# From the totals.
TO_NOTES = (4, 4.42)
TO_TAX_NOTE = (4.96, 5.46)
TO_BANK = (5.92, 6.33)
TO_PAYMENTS = (4.04,)
# From the notes, and from the sentence about the tax.
NOTES_TO_TAX_NOTE = 2.46
NOTES_TO_BANK = 3.42
TAX_NOTE_TO_PAYMENTS = 3.83
# A text can have one or two empty lines.
TEXT_DISTANCES = (LINE, 2 * LINE, 3 * LINE)
# From the last line of a full page to the number of the page.
ABOVE_NUMBER = 4
TAX_NOTE = re.compile(r"\[[1-9][0-9]?\] \S.*")
NOTE_NUMBER = r"(?<=^\[)[0-9]+"
NOTE_TEXT = r"(?<=\]\s)\S[\s\S]*$"


class Closing:
    """The lines below the totals. Each part ends where the next one starts."""

    def __init__(self, document: Document, frame: Frame, totals: Totals, lines: Sequence[Text]) -> None:
        """Finds where the parts start; a part that is missing starts behind the last line."""
        self._document = document
        self._frame = frame
        self._last_total = totals.last_line
        self._lines = lines
        self._currency = totals.currency
        self._amount = drop_code(totals.last_amount)
        notes = [line for line in lines if TAX_NOTE.fullmatch(line.text)]
        histories = [line for line in lines if PAYMENT_HISTORY.is_known(line.text)]
        self._tax_note = self._find_first(notes, SMALL)
        self._bank = find_bank(frame, lines, totals.last_amount)
        self._payments = self._find_first(histories, MEDIUM)
        self._starts = (self._tax_note, self._bank, self._payments)

    @property
    def note_number(self) -> int | None:
        """The number of the sentence about the tax."""
        if self._tax_note == len(self._lines):
            return None
        number = self._lines[self._tax_note].search(NOTE_NUMBER)
        return int(number.text) if number else None

    def read(self, page_numbers: Sequence[Text], top: Printed, *, has_mark: bool) -> None:
        """Reads the parts that are at their places. The text of a page ends above its number.

        `top` has what the first lines of the document say. The sentence about the tax belongs to a mark in the
        table; without one it is not certain.
        """
        notes = self._lines[: min(self._starts)]
        flow = _measure_flow(self._frame, page_numbers)
        if self._is_text_block(notes, flow):
            self._document.data.read("notes", *notes)
            warn_about(self._document, filter(starts_with_label, notes))
        if has_mark and self._is_placed(self._tax_note, TO_TAX_NOTE, NOTES_TO_TAX_NOTE):
            self._read_tax_note(self._lines[self._tax_note])
        if self._is_placed(self._bank, TO_BANK, NOTES_TO_BANK):
            read_bank(self._document, self._frame, self._take(self._bank))
        if self._is_placed(self._payments, TO_PAYMENTS, TAX_NOTE_TO_PAYMENTS):
            lines = self._take(self._payments)
            day = top.get("payment_date", "")
            receipt = Receipt(day, self._amount, top.get("receipt_number", ""))
            reader = PaymentReader(self._document, self._frame, self._currency)
            reader.read(lines, receipt)

    def _find_first(self, lines: Sequence[Text], size: float) -> int:
        """Returns the place of the first line that has this size, or that of the end."""
        found = [line for line in lines if self._frame.is_text(line, size)]
        first = next(iter(found), None)
        return self._lines.index(first) if first else len(self._lines)

    def _take(self, start: int) -> Sequence[Text]:
        """Returns the lines of a part."""
        ends = [other for other in self._starts if other > start]
        end = min(ends, default=len(self._lines))
        return self._lines[start:end]

    def _is_placed(self, start: int, below_totals: Sequence[float], below_text: float) -> bool:
        """Tells whether a part is there, at the right distance from what is above it."""
        if start == len(self._lines):
            return False
        above = self._lines[start - 1] if start else self._last_total
        distances = (below_text,) if start else below_totals
        return self._frame.is_below(above, self._lines[start], *distances)

    def _is_text_block(self, lines: Sequence[Text], flow: TextFlow) -> bool:
        """Tells whether the first lines are a text whose lines follow each other, also from page to page."""
        if not lines or not all(map(self._frame.is_text, lines)):
            return False
        is_near = self._start_below(lines, flow)
        go_on = [self._goes_on(*pair, flow) for pair in pairwise(lines)]
        return is_near and all(go_on)

    def _start_below(self, notes: Sequence[Text], flow: TextFlow) -> bool:
        """Tells whether the notes start below the totals, or on the next page because they had no space."""
        if not self._frame.is_below(self._last_total, notes[0], *TO_NOTES):
            return False
        distance = self._frame.scale(max(TO_NOTES))
        return flow.can_start(self._last_total, notes, distance)

    def _goes_on(self, above: Text, line: Text, flow: TextFlow) -> bool:
        if not self._frame.is_below(above, line, *TEXT_DISTANCES):
            return False
        if above.page == line.page:
            return True
        return flow.goes_on(above, line, self._frame.scale(LINE))

    def _read_tax_note(self, line: Text) -> None:
        note = self._document.data.add_row("tax_notes")
        note.read("number", line.search(NOTE_NUMBER), convert=int)
        note.read("text", line.search(NOTE_TEXT))
        for mark in ("[", "]"):
            self._document.fixed_text(line, mark)


def _measure_flow(frame: Frame, page_numbers: Sequence[Text]) -> TextFlow:
    """Measures where the text of each page starts and ends."""
    top = frame.scale(min(PAGE_TOP))
    space = frame.scale(ABOVE_NUMBER)
    bodies = {}
    for number in page_numbers:
        bodies[number.page] = Body(top, number.top - space)
    return TextFlow(bodies)
