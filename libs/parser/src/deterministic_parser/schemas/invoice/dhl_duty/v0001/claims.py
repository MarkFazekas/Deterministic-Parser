"""Claims labels, values and texts that are printed again, and remembers what it has read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import BY_PLACE, CLEAR_LABELS, STATUS
from deterministic_parser.schemas.invoice.dhl_duty.v0001.places import LABEL

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence
    from datetime import date
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.places import Sheet

    type Printed = str | Decimal | date
    type Convert = Callable[[str], Printed | None]

NUMBER_BEHIND = r"\S*[0-9]\S*$"
# What stands below a barcode, with a gap behind each sign.
BARCODE = "*{}*"


class Titled(NamedTuple):
    """A label, and what stands behind it in the same text."""

    label: Text
    rest: Text | None


def split_end(text: Text | None, form: str = NUMBER_BEHIND) -> Titled | None:
    """Splits a text before its last word, if that has a form such as that of a number."""
    if text is None:
        return None
    rest = text.search(form)
    label = text.leave_out(rest) if rest else text
    return Titled(label, rest) if label else None


class Claims:
    """Claims the texts of one document."""

    def __init__(self, document: Document, sheet: Sheet, labels: Iterable[Text | None]) -> None:
        """Takes the labels behind which something else stands; those with a place of their own are known."""
        self.document = document
        self.sheet = sheet
        alone = [sheet.find(name + LABEL) for name in BY_PLACE]
        # All labels together tell whether the language is known.
        printed = [text for text in (*alone, *labels) if text]
        self.is_foreign = document.is_foreign(printed)
        self.found: dict[str, Printed] = {}
        # The names of the values that are not printed again where they should be.
        self.lonely: set[str] = set()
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
        role = self._roles.get(text.text)
        if role is not None:
            return role == label.role and self.document.fixed_text(text, text.text)
        is_claimed = self.document.label_by_place(text, label)
        if is_claimed:
            self._roles[text.text] = label.role
        return is_claimed

    def label_at(self, name: str) -> bool:
        """Claims the label with a place of its own."""
        printed = self.sheet.find(name + LABEL)
        return self.label(printed, BY_PLACE[name])

    def read(self, name: str, *parts: Text | None, convert: Convert = str) -> None:
        """Reads a value of the document."""
        answer = self.document.data.read(name, *parts, convert=convert)
        if answer is not None:
            self.found[name] = answer

    def read_field(self, name: str, convert: Convert) -> None:
        """Reads the value at its place if its label is the right one."""
        if self.label_at(name):
            self.read(name, self.sheet.find(name), convert=convert)

    def repeat(self, text: Text | None, name: str, form: str = "{}") -> None:
        """Claims a value that is printed again. If it is not the same, it stays a leftover."""
        if name not in self.found:
            return
        expected = form.format(self.found[name])
        if text is None:
            self.lonely.add(name)
        elif squash(text.text) == squash(expected):
            self.document.fixed_text(text, text.text)

    def warn_about_stamps(self, lines: Sequence[Text]) -> None:
        """Warns about each line of a sentence that may say something about the state of the document."""
        stamps = [line for line in lines if STATUS.is_stamp(line.text)]
        others = [line for line in lines if line not in stamps]
        STATUS.warn_about_lines(self.document, stamps)
        STATUS.warn_about_prose(self.document, others)


def has_clear_label(text: Text) -> bool:
    """Tells whether a text has a label in it that nobody writes into a sentence."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)


def squash(text: str) -> str:
    """Leaves out all gaps."""
    return "".join(text.split())
