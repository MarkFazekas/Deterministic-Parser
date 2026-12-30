"""Reads the lines below the total, which the issuer writes, and in which the program puts some sentences of its own."""

from dataclasses import dataclass, field
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import Usual, has_label_with_colon, warn_about_labels
from deterministic_parser.schemas.invoice.innvoice.v0001.frame import SAME_DISTANCE, starts_at
from deterministic_parser.schemas.invoice.innvoice.v0001.labels import (
    CLEAR_LABELS,
    FIELD_LABELS,
    MADE_FROM_PROFORMA,
    PAID,
    PROFORMA_NUMBER,
)
from deterministic_parser.schemas.invoice.innvoice.v0001.values import PROFORMA_FORM
from deterministic_parser.schemas.spacing import SHORTEST_DISTANCE, measure_distance
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.innvoice.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.innvoice.v0001.table import Body

# To the left of everything else.
NOTES_LEFT = 29.3
TO_NOTES = 30.6
# A line that ends to the right of this can go on on the next one, which has no sign of it.
FULL_LINE = 480
MEANING_LABEL = r"^0% - [^\s:]+:(?= )"
SOME_NUMBER = r"\S*[0-9]\S*(?<![.,])"
# What makes a label at the start of a line one with a value, unlike "Total loss is not covered".
LABEL_END = r"^\s*:|^[\W_]*[0-9]"


@dataclass(slots=True)
class Notes:
    """The lines, and what the known sentences among them say."""

    lines: Sequence[Text]
    # What the codes of the VAT rates stand for. One that can go on on the next line is not known, so it is empty.
    meanings: dict[str, set[str]] = field(default_factory=dict)
    known: list[Text] = field(default_factory=list)
    proforma_numbers: list[Text] = field(default_factory=list)
    is_paid: bool = False

    @property
    def names(self) -> dict[str, str]:
        """What each code stands for, if the notes say only one thing about it."""
        names = {}
        for code, meanings in self.meanings.items():
            if len(meanings) == 1:
                names[code] = "".join(meanings)
        return names

    def understand(self, line: Text, codes: Collection[str]) -> bool:
        """Tells whether a line is a known sentence, and keeps what it says."""
        number = _find_proforma_number(line)
        if number:
            self.proforma_numbers.append(number)
            return True
        if PAID.is_known(line.text):
            self.is_paid = True
            return True
        return self._understand_code(line, codes)

    def _understand_code(self, line: Text, codes: Collection[str]) -> bool:
        """Looks for a line such as "0% - KTX: No tax", in which the code is that of a rate in the summary."""
        label = line.search(MEANING_LABEL)
        if label is None:
            return False
        code = label.text.removesuffix(":")
        if code not in codes:
            return False
        is_whole = line.right < FULL_LINE
        meanings = self.meanings.setdefault(code.removeprefix("0% - "), set())
        meanings.add(line.leave_out(label).text if is_whole else "")
        return is_whole


def find_notes(document: Document, body: Body) -> Notes:
    """Finds the lines and understands the sentences in them, before anything is read."""
    rates = body.summary.rates if body.summary else ()
    codes = {rate.name.text for rate in rates}
    notes = Notes(_find_lines(document, body))
    notes.known += [line for line in notes.lines if notes.understand(line, codes)]
    return notes


def read_notes(claims: Claims, notes: Notes, own_number: str | None) -> None:
    """Reads all lines into one field, and tells what the known sentences say in others.

    `own_number` is that of a proforma, which it repeats here.
    """
    document = claims.document
    if not notes.lines:
        return
    document.data.read("notes", *notes.lines)
    others = [line for line in notes.lines if line not in notes.known]
    warn_about_labels(document, others, Usual(in_sentences=CLEAR_LABELS))
    for line in others:
        claims.warn_about_state(line)
    if notes.is_paid:
        document.data.derive("is_paid", True)  # noqa: FBT003 -- it is the value of a field
    _read_proforma_number(document, notes, own_number)
    for code, meanings in notes.meanings.items():
        if len(meanings) > 1:
            message = f'The notes say several things about the VAT code "{code}", so its `name` is empty.'
            document.warn("contradictory_name", message, notes.lines[0].page)


def _read_proforma_number(document: Document, notes: Notes, own_number: str | None) -> None:
    for printed in notes.proforma_numbers:
        warn_about_form(document, printed, "the number of a proforma", PROFORMA_FORM)
    different = {number.text for number in notes.proforma_numbers}
    if len(different) == 1:
        document.data.derive("proforma_number", *different)
    elif different:
        message = "The notes have several numbers of a proforma, so `proforma_number` is empty."
        document.warn("contradictory_number", message, notes.lines[0].page)
    if own_number and different and different != {own_number}:
        message = f'The proforma has the number "{own_number}" at the top, but another one in the notes.'
        document.warn("contradictory_number", message, notes.lines[0].page)


def _find_lines(document: Document, body: Body) -> Sequence[Text]:
    """Finds the lines, or none if one of them can be something else."""
    words = body.summary.words if body.summary else None
    if words is None:
        return ()
    lines = [line for line in body.below if starts_at(line, NOTES_LEFT)]
    highest = words.top + TO_NOTES - SAME_DISTANCE
    if any(_has_label(document, line) for line in lines):
        return ()
    if any(line.top < highest for line in lines):
        return ()
    distances = [measure_distance(*pair) for pair in pairwise(lines)]
    return lines if min(distances, default=SHORTEST_DISTANCE) >= SHORTEST_DISTANCE else ()


def _has_label(document: Document, line: Text) -> bool:
    # None of the clear labels is an amount, so a sentence can have each of them.
    if has_label_with_colon([line], CLEAR_LABELS):
        return True
    found = document.split_label(line, *FIELD_LABELS)
    if found is None:
        return False
    rest = line.leave_out(found.wording)
    return not rest or rest.search(LABEL_END) is not None


def _find_proforma_number(line: Text) -> Text | None:
    """Finds the number in one of the two sentences that name a proforma."""
    number = line.search(SOME_NUMBER)
    if number is None:
        return None
    words = line.leave_out(number).text
    is_known = MADE_FROM_PROFORMA.is_known(words) or PROFORMA_NUMBER.is_known(words)
    return number if is_known else None
