"""Claims labels, by their wording in a known language and by their place in an unknown one."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.netfone.v0001.labels import LABELS

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text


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
        if not text or text.search("[0-9]"):
            return False
        role = self._roles.get(text.text)
        if role is not None:
            return role == label.role and self.document.fixed_text(text, text.text)
        is_claimed = self.document.label_by_place(text, label)
        if is_claimed:
            self._roles[text.text] = label.role
        return is_claimed

    def label_all(self, printed: Sequence[Text], labels: Sequence[Label]) -> bool:
        """Claims several labels, also those behind one that is not known, and tells whether all of them are."""
        are_claimed = tuple(map(self.label, printed, labels, strict=True))
        return all(are_claimed)


def resembles_label(text: Text) -> bool:
    """Tells whether a free text is the same as a label of the layout."""
    return any(label.resembles(text.text) for label in LABELS)
