"""Claims labels, by their wording in a known language and by their place in an unknown one."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001.labels import STATUS

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Label, Text


class Field(NamedTuple):
    """A label with a colon, and what stands behind it on the same line."""

    label: Text
    rest: Text


def split_field(line: Text) -> Field | None:
    """Splits a line behind its first colon, if there are only words before the colon and something behind it.

    It needs no known label, because the labels tell the language only after they are found. That is why
    `document.split_label` does not fit. The form of each value tells whether there is more behind the label.
    """
    label = line.search("^[^:0-9]+:")
    rest = line.leave_out(label) if label else None
    return Field(label, rest) if label and rest and line.is_single else None


class Claims:
    """Claims the labels of one document."""

    def __init__(self, document: Document, printed: Iterable[Text]) -> None:
        """Takes all texts of the document that may be labels, because they tell together whether it is foreign."""
        self.document = document
        self.is_foreign = document.is_foreign(printed)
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

    def warn_about_sentence(self, sentence: Text) -> None:
        """Warns about a sentence that nobody knows, because it can change what the document is worth."""
        message = f'"{sentence.text}" is not a known sentence. It may change what the document is worth.'
        self.document.warn("unknown_message", message, sentence)

    def warn_about_stamp(self, text: Text | None) -> None:
        """Warns about a free text in capitals only, or that is only a word such as "Void", which can be meant as a stamp."""
        if text is None:
            return
        is_in_capitals = text.text.isupper() and not text.search("[0-9]")
        if is_in_capitals or STATUS.is_alone(text.text):
            self.warn_about_sentence(text)
