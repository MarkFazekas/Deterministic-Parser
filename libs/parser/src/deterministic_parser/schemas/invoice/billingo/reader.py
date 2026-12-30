"""Claims labels, also in a language that the schema does not know.

In a known language, every label must have a known wording. In an unknown one, the place says what a label is, and each
part of the schema asks for a second signal where a place alone is not enough.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import join

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.status_words import StatusWords


class Reader(NamedTuple):
    """What all parts of the schema need: the document, whether its language is unknown, and the words about its state."""

    document: Document
    is_foreign: bool
    status: StatusWords

    def claim(self, text: Text | None, label: Label) -> bool:
        """Claims a label. In an unknown language its place says what it is, so any wording without a digit will do."""
        if self.is_foreign and text and not text.search("[0-9]"):
            return self.document.label_by_place(text, label)
        return self.document.label(text, label)

    def repeat(self, first: Lines, others: Lines) -> None:
        """Claims what a page repeats from the first one, if it is exactly the same."""
        if join(first, "\n") == join(others, "\n"):
            for line in others:
                self.document.fixed_text(line, line.text)
