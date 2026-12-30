"""Reads the title, the kind of the document, its number and the sentence beside that.

The kind decides what the document is worth: a proforma is no invoice. So only a known wording of the title says it, and
nothing else ever does.
"""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001 import labels
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import (
    CODE,
    PROFORMA_NUMBER,
    YEAR_NUMBER,
    parse_code,
)
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import LEFT, RIGHT, TITLE, is_text, join_word
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Form, fits
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.top import Top

WIDTH = RIGHT - LEFT
# Every number has groups, but only the known label says that it is the number of the document if it has none.
NUMBER_ENTRY = Form(labels.INVOICE_NUMBER, CODE, WIDTH, certain="[A-Z0-9]+(?:-[A-Z0-9]+)+", is_code=True)
WORD_WITH_DIGIT = r"\S*[0-9]\S*"
CONTRADICTION = "contradictory_kind"
KINDS: Mapping[Label, str] = MappingProxyType(
    {
        labels.INVOICE: "invoice",
        labels.AFTER_PROFORMA: "invoice",
        labels.PROFORMA: "proforma",
        labels.CREDIT_NOTE: "credit note",
        labels.ADVANCE_INVOICE: "advance invoice",
        labels.FINAL_INVOICE: "final invoice",
    }
)
# Their titles have the number of another document.
WITH_NUMBER = (labels.AFTER_PROFORMA, labels.CREDIT_NOTE, labels.FINAL_INVOICE)


class Title(NamedTuple):
    """The words of a title without the number of another document, and that number."""

    wording: str
    number: str | None

    @property
    def kind(self) -> str | None:
        """What a known wording says."""
        possible = WITH_NUMBER if self.number else KINDS
        known = [KINDS[label] for label in possible if label.is_known(self.wording)]
        return known[0] if known else None


def list_title_words(top: Top) -> Iterator[Text]:
    """Lists the lines of the title without the numbers in them, which stand before the words of some titles."""
    for line in top.title:
        number = line.search(WORD_WITH_DIGIT)
        yield line.leave_out(number) if number else line


def read_title(reader: Reader, top: Top) -> str | None:
    """Reads the title and the number of another document in it, and returns the kind of the document."""
    document = reader.document
    if not all(is_text(line, TITLE) for line in top.title):
        return None
    title = _split_title(join_word(top.title, WIDTH))
    document.data.read("title", *top.title)
    if title.number:
        document.data.derive("other_document_number", title.number)
        warn_about_form(document, top.title[0], "the number of a document", printed=title.number)
    kind = title.kind
    if kind:
        document.data.derive("kind", kind)
    else:
        message = f'The title "{title.wording}" does not say for certain what kind of document it is, so `kind` is empty; it may be a proforma or a credit note.'
        document.warn("unknown_kind", message, top.title[0])
    return kind


def read_number(reader: Reader, top: Top) -> str:
    """Reads the sentence below the title and the number of the document, and returns the number."""
    for sentence in top.sentence:
        if is_text(sentence):
            reader.read_sentence("electronic_note", sentence, labels.ELECTRONIC)
    are_texts = all(map(is_text, top.number))
    entry = reader.split_first(top.number, NUMBER_ENTRY) if are_texts else None
    if entry is None or parse_code(entry.joined) is None:
        return ""
    reader.read_entry("invoice_number", entry, labels.INVOICE_NUMBER)
    return entry.joined


def check_kind(document: Document, kind: str, number: str, total: Decimal) -> None:
    """Warns if the number or the total does not fit the kind. They are no proof, so the kind stays as it is printed."""
    is_proforma = kind == "proforma"
    other_form = YEAR_NUMBER if is_proforma else PROFORMA_NUMBER
    if fits(other_form, number):
        document.warn(CONTRADICTION, f'The title says that this is of the kind "{kind}", but its number is "{number}".')
    signed = -total if kind == "credit note" else total
    if signed < 0:
        document.warn(CONTRADICTION, f'The title says that this is of the kind "{kind}", but its total is {total}.')


def _split_title(printed: str) -> Title:
    first, *others = re.findall(WORD_WITH_DIGIT, printed) or [""]
    number = None if others else parse_code(first)
    if number is None:
        return Title(printed, None)
    words = [word for word in printed.split() if word != number]
    return Title(" ".join(words), number)
