"""Claims labels, and knows the rule for those in other languages than English and German."""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block, Frame

# A label in another language, before its value on the same line.
SOME_LABEL = r"^[^:0-9]{1,60}:(?=\s|$)"


class Entry(NamedTuple):
    """A line that starts with a label, and what follows on it, which may be nothing."""

    label: Text
    rest: Text


class Reader(NamedTuple):
    """What all parts of the schema need: the document, its places, and whether its labels are in another language."""

    document: Document
    frame: Frame
    # Then a label is accepted by its place. Otherwise an unknown wording means something else, so it stays a leftover.
    is_foreign: bool

    def claim(self, text: Text, label: Label) -> bool:
        """Claims a label. One with digits is more than a label, unless it is known."""
        if self.is_foreign and not text.search("[0-9]"):
            return self.document.label_by_place(text, label)
        return self.document.label(text, label)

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


def runs_into_label(block: Block, *known: Label) -> bool:
    """Tells whether a line below the first one starts with a label. Then it does not continue the text above it."""
    _, *below = block.lines
    return any(_starts_with_label(line, known) for line in below)


def _starts_with_label(line: Text, known: Iterable[Label]) -> bool:
    if line.search(SOME_LABEL):
        return True
    return any(split_known(line, label) for label in known)
