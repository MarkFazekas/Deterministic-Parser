"""Claims labels, values and texts that are printed again, and remembers what it has read."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.postal_services.v0001.labels import CLEAR_LABELS, STATUS
from deterministic_parser.schemas.invoice.postal_services.v0001.values import squash

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence
    from datetime import date
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text

    type Printed = str | Decimal | date
    type Convert = Callable[[str], Printed | None]


class Claims:
    """Claims the texts of one document."""

    def __init__(self, document: Document, printed: Iterable[Text]) -> None:
        """Takes every text that may be a label. All together tell whether the language is known."""
        self.document = document
        self.is_foreign = document.is_foreign(printed)
        self.found: dict[str, Printed] = {}
        self._roles: dict[str, str] = {}

    def label(self, text: Text | None, label: Label) -> bool:
        """Claims a label, and tells whether what belongs to it can be read.

        In an unknown language the place says what it is. Then a text with a digit is no label, and neither is one
        that is already the label of something else. A label that is printed again causes no second warning.
        """
        if text is None or not self.is_foreign:
            return self.document.label(text, label)
        if text.search("[0-9]"):
            return False
        printed = squash(text.text)
        role = self._roles.get(printed)
        if role is not None:
            return role == label.role and self.document.fixed_text(text, text.text)
        is_claimed = self.document.label_by_place(text, label)
        if is_claimed:
            self._roles[printed] = label.role
        return is_claimed

    def read(self, name: str, *parts: Text | None, convert: Convert = str) -> None:
        """Reads a value of the document."""
        answer = self.document.data.read(name, *parts, convert=convert)
        if answer is not None:
            self.found[name] = answer

    def repeat(self, text: Text | None, name: str) -> bool:
        """Claims a text that is printed again, and tells whether it is the same. Otherwise, it stays a leftover."""
        printed = squash(text.text) if text else None
        if text is None or printed != self.squash(name):
            return False
        return self.document.fixed_text(text, text.text)

    def squash(self, name: str) -> str:
        """Returns what was read, without gaps, or an empty text."""
        return squash(str(self.found.get(name, "")))

    def warn_about_stamps(self, lines: Sequence[Text]) -> None:
        """Warns about each line of a sentence that may say something about the state of the document."""
        stamps = [line for line in lines if STATUS.is_stamp(line.text)]
        others = [line for line in lines if line not in stamps]
        STATUS.warn_about_lines(self.document, stamps)
        STATUS.warn_about_prose(self.document, others)


def has_clear_label(text: Text) -> bool:
    """Tells whether a text has a label in it that nobody writes into a sentence."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)
