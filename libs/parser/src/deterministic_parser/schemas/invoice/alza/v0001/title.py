"""Reads the title with the kind and the number of the document, and the sentence beside it.

The kind decides what the document is worth. So only a known wording says it, and nothing else ever does. The title
repeats the kind that the first row of the details has, which tells where the number starts.
"""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import labels
from deterministic_parser.schemas.invoice.alza.v0001.codes import NUMBER, USUAL_NUMBER, convert
from deterministic_parser.schemas.invoice.alza.v0001.frame import WIDE, is_text, is_text_from

if TYPE_CHECKING:
    from collections.abc import Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.alza.v0001.details import Details
    from deterministic_parser.schemas.invoice.alza.v0001.parts import Top
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Entry, Reader

SUBTITLE_LEFT = 338.6
SUBTITLE_SIZE = 10.9
DASH_LEFT = 568.4
CONTRADICTION = "contradictory_kind"
KINDS: Mapping[Label, str] = MappingProxyType({labels.INVOICE: "invoice", labels.CREDIT_NOTE: "credit note"})
WORDS = r"[^\W\d_]+(?: [^\W\d_]+)*"


class Title(NamedTuple):
    """The parts of a title."""

    words: Text
    # Empty if the document has none.
    number: Text


def read_title(reader: Reader, top: Top) -> str | None:
    """Reads the title if the row of the kind repeats its words, and returns the kind of the document."""
    title = split_title(top.title, top.kind)
    kind = top.kind
    if title is None or not reader.claim(kind.label, labels.KIND):
        return None
    document = reader.document
    words = title.words.text
    document.data.read("title", title.words)
    document.fixed_text(kind.printed, words)
    number = title.number
    if number and document.data.read("invoice_number", number, convert=convert(NUMBER)):
        dash = top.title.leave_out(title.words).leave_out(number)
        document.fixed_text(dash, "-")
        reader.check_form(number, USUAL_NUMBER, "number of the document")
    return _read_kind(document, title.words)


def _read_kind(document: Document, words: Text) -> str | None:
    printed = words.text
    for label, kind in KINDS.items():
        if label.is_known(printed):
            document.data.derive("kind", kind)
            return kind
    message = f'The title "{printed}" does not say for certain what kind of document it is, so `kind` is empty; it may be a credit note.'
    document.warn("unknown_kind", message, words)
    return None


def split_title(title: Text, kind: Entry) -> Title | None:
    """Splits the title behind the words of the kind."""
    row = kind.printed
    if not is_text(row) or not row.search(f"^{WORDS}$"):
        return None
    words = title.search(f"^{re.escape(row.text)}(?= - |$)")
    if words is None:
        return None
    dash = title.leave_out(words).search("^-")
    number = title.leave_out(words)
    return Title(words, number.leave_out(dash) if dash else number)


def read_subtitle(reader: Reader, top: Top) -> None:
    """Reads the sentence below the title, and the dash at the right edge that every document has."""
    for cell in top.subtitle.cells:
        if is_text_from(cell, DASH_LEFT, SUBTITLE_SIZE, WIDE):
            reader.document.fixed_text(cell, "-")
        elif is_text_from(cell, SUBTITLE_LEFT, SUBTITLE_SIZE) and reader.claim(cell, labels.SUBTITLE):
            reader.document.data.derive("subtitle", cell.text)


def check_kind(reader: Reader, kind: str, total: Decimal, details: Details) -> None:
    """Warns if the rest of the document does not fit the kind, which stays as it is printed."""
    is_credit = kind == "credit note"
    signed = -total if is_credit else total
    start = f'The title says that this is of the kind "{kind}", but'
    if signed < 0:
        reader.document.warn(CONTRADICTION, f"{start} its total is {total}.")
    # Without the rows of the details, nothing is known about an original invoice.
    if details.rows and details.has_original != is_credit:
        message = "it names an original invoice" if details.has_original else "it names no original invoice"
        reader.document.warn(CONTRADICTION, f"{start} {message}.")
