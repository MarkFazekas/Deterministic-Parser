"""Reads what is printed in words: the title, the total in words, the closing note and the name of the program."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billsoft.v0001.labels import (
    BASED_ON_PROFORMA,
    IN_WORDS,
    INVOICE,
    OTHER_LABELS,
    PROFORMA,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.values import parse_code
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import Foot

CONTRADICTION = "contradictory_kind"
KINDS = ((INVOICE, "invoice"), (PROFORMA, "proforma"))
# Such as "say Twenty 00/100".
TOTAL_IN_WORDS = r"^[^\W\d_][^0-9:]* [0-9]{2}/100$"
SOME_NUMBER = r"\S*[0-9]\S*(?<![.,])"


def read_title(document: Document, title: Text | None) -> str | None:
    """Reads the title as it is printed, and returns the kind if the title is a known one."""
    if title is None or title.search("[0-9:]"):
        return None
    if any(label.resembles(title.text) for label in OTHER_LABELS):
        return None
    document.data.read("title", title)
    for label, kind in KINDS:
        if label.is_known(title.text):
            document.data.derive("kind", kind)
            return kind
    message = f'"{title.text}" is not a known title, so `kind` is empty; it may be an invoice or a proforma.'
    document.warn("unknown_kind", message, title)
    return None


def check_kind(document: Document, title: Text | None, kind: str | None, total: Decimal) -> None:
    """Warns if a known title contradicts the total. The kind stays as it is printed."""
    if kind and total < 0:
        document.warn(
            CONTRADICTION, f'The title says that this is of the kind "{kind}", but its total is {total}.', title
        )


def read_total_in_words(claims: Claims, words: Text) -> None:
    """Reads the line as it is printed. Nobody compares the words with the total.

    Every document has it, and its form is certain in any language, so it needs no warning.
    """
    if words.search(TOTAL_IN_WORDS) is None:
        return
    start = words.find_words(IN_WORDS)
    is_known = start is not None and start.left == words.left
    if is_known or claims.is_foreign:
        claims.document.data.read("total_in_words", words)


def read_closing_note(claims: Claims, note: Text, kind: str | None) -> None:
    """Reads the sentences below the total, and the number of another document in them."""
    if note.search(":") or note.search(r"[^\W\d_]{2}") is None:
        return
    document = claims.document
    document.data.read("closing_note", note)
    number = note.search(SOME_NUMBER)
    words = note.leave_out(number) if number else note
    if number and parse_code(number.text) and words.search("[0-9]") is None:
        document.data.derive("other_document_number", number.text)
        warn_about_form(document, number, "the number of a document")
    if not BASED_ON_PROFORMA.is_known(words.text):
        claims.warn_about_sentence(note)
    elif kind == "proforma":
        document.warn(
            CONTRADICTION,
            f'The title says that this is of the kind "{kind}", but it has a closing note of an invoice.',
            note,
        )


def read_program(claims: Claims, foot: Foot) -> None:
    """Returns what the program prints about itself, which is no data."""
    for name, text in (("program", foot.program), ("program_note", foot.program_note)):
        claims.document.variable_text(name, text)
        claims.warn_about_stamp(text)
