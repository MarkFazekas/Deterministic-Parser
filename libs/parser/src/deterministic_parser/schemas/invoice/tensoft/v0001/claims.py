"""Claims labels, by their wording in a known language and by their place in an unknown one."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import Usual, read_free_text
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import (
    CLEAR_IN_NOTE,
    CLEAR_LABELS,
    SENTENCE_LABELS,
    SHARED_LABELS,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text

USUAL_IN_NOTE = Usual(in_sentences=SENTENCE_LABELS)


class Claims:
    """Claims the texts of one document."""

    def __init__(self, document: Document, printed: Iterable[Text]) -> None:
        """Takes all texts of the document that may be labels, because they tell together whether it is foreign."""
        self.document = document
        telling = [text for text in printed if not _is_shared(text)]
        self.is_foreign = document.is_foreign(telling)
        self._roles: dict[str, str] = {}

    def label(self, text: Text, label: Label) -> bool:
        """Claims a label, and tells whether what belongs to it can be read.

        In an unknown language the place says what it is. Then a text with a digit is no label, and neither is one
        that is already the label of something else. A label that is printed again causes no second warning.
        """
        if not self.is_foreign:
            return self.document.label(text, label)
        if text.search("[0-9]"):
            return False
        role = self._roles.get(text.text)
        if role is not None:
            return role == label.role and self.document.fixed_text(text, text.text)
        is_claimed = self.document.label_by_place(text, label)
        if is_claimed:
            self._roles[text.text] = label.role
        return is_claimed

    def label_all(self, printed: Sequence[Text], labels: Sequence[Label]) -> bool:
        """Claims each label, also after one that is not known, and tells whether all are claimed."""
        are_claimed = tuple(map(self.label, printed, labels, strict=True))
        return all(are_claimed)

    def read_text(self, name: str, lines: Sequence[Text]) -> bool:
        """Reads a name or an address, and tells whether it is read."""
        return bool(lines) and read_free_text(self.document, name, lines, clear=CLEAR_LABELS)

    def read_note(self, name: str, lines: Sequence[Text]) -> bool:
        """Reads sentences, which can have the words of a label, and tells whether they are read."""
        if not lines:
            return False
        return read_free_text(self.document, name, lines, clear=CLEAR_IN_NOTE, usual=USUAL_IN_NOTE)


def _is_shared(text: Text) -> bool:
    return any(label.is_known(text.text) for label in SHARED_LABELS)
