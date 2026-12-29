"""Claims labels, and knows the rule for those in a language that the schema does not know."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.elopage.v0001.dates import parse_date, parse_update_date
from deterministic_parser.schemas.invoice.elopage.v0001.labels import INLINE_LABELS, PAYMENT_LABELS
from deterministic_parser.schemas.named_dates import parse_named_date

if TYPE_CHECKING:
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block, Frame

# A label in another language, before its value on the same line.
SOME_LABEL = r"^[^:0-9]{1,60}:(?=\s|$)"

# The end of a label, also in the middle of a line.
ANY_LABEL = r"\S:(?=\s|$)"
VALUE_LABELS = (*INLINE_LABELS, *PAYMENT_LABELS)


class Entry(NamedTuple):
    """A line that starts with a label, and what follows on it, which may be nothing."""

    label: Text
    rest: Text


class Field(NamedTuple):
    """A field of the output model with its label."""

    name: str
    label: Label


class Reader(NamedTuple):
    """What all parts of the schema need: the document, its places, and whether its labels are in another language."""

    document: Document
    frame: Frame
    # Then a label is accepted by its place. Otherwise an unknown wording means something else, so it stays a leftover.
    is_foreign: bool
    # The date of the last change as it is printed. It has the weekday, so it helps to find out the language.
    updated: str = ""

    def claim(self, text: Text, label: Label) -> bool:
        """Claims a label. One with digits is more than a label, unless it is known."""
        if self.is_foreign and not text.search("[0-9]"):
            return self.document.label_by_place(text, label)
        return self.document.label(text, label)

    def read(self, name: str, *parts: Text) -> str | None:
        """Reads the value of a label into a field of the document, or leaves it if it is more than that."""
        if not is_value(*parts):
            return None
        return self.document.data.read(name, *parts)

    def parse_date(self, text: str) -> date | None:
        """Understands a date, also one in the form of another language if the labels are in one."""
        day = parse_date(text)
        if day or not self.is_foreign:
            return day
        return parse_named_date(text, beside=self.updated)

    def parse_update_date(self, text: str) -> date | None:
        """Understands the date of the last change in the same way."""
        day = parse_update_date(text)
        if day or not self.is_foreign:
            return day
        return parse_named_date(text.removesuffix(","))

    def split(self, line: Text) -> Entry | None:
        """Splits a line after its label, if that is in another language and ends with a colon."""
        label = line.search(SOME_LABEL) if self.is_foreign else None
        return Entry(label, line.within(left=label.right)) if label else None


def split_known(line: Text, label: Label) -> Entry | None:
    """Splits a line after a label with a known wording."""
    found = line.find_words(label)
    if found is None or found.left > line.left:
        return None
    return Entry(found, line.within(left=found.right))


def has_label(text: Text, *labels: Label) -> bool:
    """Tells whether a text contains a label. Then nobody can tell where the value before it ends."""
    return any(map(text.find_words, labels))


def is_value(*texts: Text) -> bool:
    """Tells whether texts can be the value of a label.

    With another label or a word before a colon in them, nobody can tell where the value ends.
    """
    return not any(map(_has_any_label, texts))


def read_entry(reader: Reader, block: Block, field: Field, printed: dict[str, str]) -> None:
    """Reads a label and the value behind it, and adds that to what is printed."""
    first, *others = block.lines
    entry = split_known(first, field.label) or reader.split(first)
    if entry and reader.claim(entry.label, field.label):
        reader.read(field.name, entry.rest, *others)
        printed[field.name] = join_entry(entry, block)


def join_entry(entry: Entry, block: Block) -> str:
    """Returns the text behind a label with the lines that continue it."""
    _, *others = block.lines
    rest = [line.text for line in others]
    return "\n".join((entry.rest.text, *rest))


def _has_any_label(text: Text) -> bool:
    return text.search(ANY_LABEL) is not None or has_label(text, *VALUE_LABELS)
