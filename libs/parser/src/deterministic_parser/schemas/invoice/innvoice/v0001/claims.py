"""Claims labels, by their wording in a known language and by their place in an unknown one."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.innvoice.v0001.labels import STATUS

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
        if text.search("[0-9]"):
            return False
        # The table breaks a label that the summary has on one line.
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

    def warn_about_state(self, line: Text) -> None:
        """Warns about a free text that has a word such as "void", or that is in capitals only like a stamp."""
        is_in_capitals = line.text.isupper() and not line.search("[0-9]")
        if STATUS.is_in_sentence(line.text) or is_in_capitals:
            message = f'"{line.text}" may say something about the state of the document, such as that it is not valid.'
            self.document.warn("unknown_message", message, line)
