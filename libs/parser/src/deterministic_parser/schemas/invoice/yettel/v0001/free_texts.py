"""Reads names, addresses and sentences, which can have any words, and warns about those that say something else."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.yettel.v0001.labels import CLEAR, STATUS

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Fields, Text

# "o" and "u" with a tilde and a circumflex, small and large.
DOUBTFUL_LETTERS = "[\u00f5\u00fb\u00d5\u00db]"

# Seven digits or more, also in groups, as in "Phone 12 345 678". Those of a street and a postal code are shorter.
LONG_NUMBER = "[0-9](?:[ ./-]?[0-9]){6}"


class FreeTexts:
    """Reads the free texts of one document. No known label can be in them."""

    def __init__(self, document: Document) -> None:
        """Takes the document."""
        self.document = document
        self._has_doubtful_letters = False

    def party(self, name: str, lines: Sequence[Text]) -> None:
        """Reads a name or an address."""
        if not read_free_text(self.document, name, lines, clear=[CLEAR]):
            return
        self.warn_about(*lines)
        for line in lines:
            if line.search(LONG_NUMBER):
                message = f'"{line.text}" has a long number, which is usual in no name and in no address.'
                self.document.warn("unusual_number", message, line)

    def free(self, fields: Fields, name: str, *lines: Text) -> None:
        """Reads the name of a group or a payment."""
        if _has_no_label(lines):
            fields.read(name, *lines)
            self.warn_about(*lines)

    def item(self, fields: Fields, *lines: Text) -> None:
        """Reads the name of an item, which can be a deposit or a refund."""
        if _has_no_label(lines):
            fields.read("name", *lines)
            STATUS.warn_about_items(self.document, lines)
            self.note_letters(*lines)

    def unit(self, text: Text) -> None:
        """Warns about a unit that says something else."""
        STATUS.warn_about_sentences(self.document, [text])
        self.note_letters(text)

    def leave_as_text(self, name: str, *lines: Text) -> None:
        """Returns a text that is no data."""
        if self.is_prose(*lines):
            self.document.variable_text(name, *lines)

    def is_prose(self, *lines: Text) -> bool:
        """Tells whether sentences have no label in them. A short one can be a stamp, such as "This invoice is paid"."""
        if not _has_no_label(lines):
            return False
        self.warn_about(*lines)
        named = [line for line in lines if not STATUS.is_stamp(line.text)]
        STATUS.warn_about_prose(self.document, named)
        return True

    def warn_about(self, *lines: Text) -> None:
        """Warns about words such as "cancelled", and about letters that can be wrong."""
        STATUS.warn_about_lines(self.document, lines)
        self.note_letters(*lines)

    def note_letters(self, *lines: Text) -> None:
        """Warns once about letters that the files of this layout name wrongly. The text stays as it is in the file."""
        doubtful = next((line for line in lines if line.search(DOUBTFUL_LETTERS)), None)
        if doubtful is None or self._has_doubtful_letters:
            return
        self._has_doubtful_letters = True
        message = (
            "The file names the letters with a double accent as others, with a tilde or a circumflex. "
            "All texts have the letters of the file, so compare them with the page."
        )
        self.document.warn("doubtful_letters", message, doubtful)


def _has_no_label(lines: Iterable[Text]) -> bool:
    return not any(line.find_words(CLEAR, any_case=True) for line in lines)
