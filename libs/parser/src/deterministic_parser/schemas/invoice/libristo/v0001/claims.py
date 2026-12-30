"""Claims labels, by their wording in a known language and by their place in an unknown one."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import Usual, read_free_text
from deterministic_parser.schemas.invoice.libristo.v0001.labels import (
    CLEAR_IN_NOTE,
    CLEAR_LABELS,
    SENTENCE_LABELS,
    STATUS,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence
    from datetime import date
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text

    type Printed = str | Decimal | date
    type Convert = Callable[[str], Printed | None]

# Seven digits or more, also in groups, as in "Phone 12 345 678". Those of a street and a postal code are shorter.
LONG_NUMBER = "[0-9](?:[ ./-]?[0-9]){6}"


class Labelled(NamedTuple):
    """A label with a colon, and what stands behind it on the same line, if anything does."""

    label: Text
    rest: Text


def split_label(line: Text | None) -> Labelled | None:
    """Splits a line behind its first colon, if there are only words before it.

    It needs no known label, because the labels tell the language only after they are found. That is why
    `document.split_label` does not fit. The form of the value tells whether there is more behind the label.
    """
    label = line.search("^[^:0-9]+:") if line else None
    return Labelled(label, line.leave_out(label)) if line and label else None


class Claims:
    """Claims the texts of one document, and remembers which fields it has read."""

    def __init__(self, document: Document, printed: Iterable[Text | None]) -> None:
        """Takes all texts of the document that may be labels, because they tell together whether it is foreign."""
        self.document = document
        self.is_foreign = document.is_foreign(filter(None, printed))
        self.found: dict[str, Printed] = {}
        # Nothing but the sum of the quantities tells whether it is right.
        self.goods_count: Decimal | None = None
        self._roles: dict[str, str] = {}

    def label(self, text: Text | None, label: Label) -> bool:
        """Claims a label, and tells whether what belongs to it can be read.

        In an unknown language the place says what it is. Then a text with a digit is no label, and neither is one
        that is already the label of something else. A label that is printed again causes no second warning.
        """
        if not text or not self.is_foreign:
            return self.document.label(text, label)
        if text.search("[0-9]"):
            return False
        # The table breaks a label that the total has on one line.
        words = " ".join(text.text.split())
        role = self._roles.get(words)
        if role is not None:
            return role == label.role and self.document.fixed_text(text, words)
        is_claimed = self.document.label_by_place(text, label)
        if is_claimed:
            self._roles[words] = label.role
        return is_claimed

    def label_all(self, printed: Sequence[Text], labels: Sequence[Label]) -> bool:
        """Claims each label, also after one that is not known, and tells whether all are claimed."""
        are_claimed = tuple(map(self.label, printed, labels, strict=True))
        return all(are_claimed)

    def read(self, name: str, *parts: Text | None, convert: Convert = str) -> bool:
        """Reads a value of the document, and tells whether it is understood."""
        answer = self.document.data.read(name, *parts, convert=convert)
        if answer is None:
            return False
        self.found[name] = answer
        return True

    def read_field(self, name: str, field: Labelled | None, label: Label, convert: Convert) -> None:
        """Reads what stands behind a label. A value that is not understood stays a leftover."""
        if field and self.label(field.label, label):
            self.read(name, field.rest, convert=convert)

    def read_block(self, name: str, lines: Sequence[Text]) -> bool:
        """Reads a free text without labels of its own, such as a name with its address."""
        if not lines or not read_free_text(self.document, name, lines, clear=CLEAR_LABELS):
            return False
        self.found[name] = "\n".join(line.text for line in lines)
        STATUS.warn_about_lines(self.document, lines)
        for line in lines:
            if line.search(LONG_NUMBER):
                warn_about_form(self.document, line, "a line at this place", "")
        return True

    def read_note(self, name: str, lines: Sequence[Text]) -> None:
        """Reads a note, of which each line can say something about the state of the document."""
        usual = Usual(in_sentences=SENTENCE_LABELS)
        if lines and read_free_text(self.document, name, lines, clear=CLEAR_IN_NOTE, usual=usual):
            self.found[name] = lines[0].text
            STATUS.warn_about_sentences(self.document, lines)

    def derive(self, name: str, answer: Printed) -> None:
        """Stores what follows from another text."""
        self.document.data.derive(name, answer)
        self.found[name] = answer

    def fix(self, *parts: Text | None) -> None:
        """Claims signs and repeated texts, whose content is already checked."""
        for part in filter(None, parts):
            self.document.fixed_text(part, part.text)
