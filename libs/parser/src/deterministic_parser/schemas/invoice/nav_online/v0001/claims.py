"""Claims labels, by their wording in a known language and by their place in an unknown one."""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Label, Text


class Field(NamedTuple):
    """A label with a colon, and what stands behind or below it, which can be nothing."""

    label: Text
    rest: Text


def split_field(text: Text) -> Field | None:
    """Splits a text behind its first colon, if it is one text with only words before the colon.

    It needs no known label, because the labels tell the language only after they are found. That is why
    `document.split_label` does not fit. The form of each value tells whether there is more behind the label.
    """
    label = text.search("^[^:0-9]+:")
    if label is None or not text.is_single:
        return None
    return Field(label, text.leave_out(label))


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
        that is already the label of something else.
        """
        if not self.is_foreign:
            return self.document.label(text, label)
        role = self._roles.setdefault(text.text, label.role)
        if role != label.role or text.search("[0-9]"):
            return False
        return self.document.label_by_place(text, label)
