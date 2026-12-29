"""Claims labels, also in a language that the schema does not know.

In a known language, every label must have a known wording. In an unknown one, the place says what a label is, and each
part of the schema asks for a second signal: the form of the value, or sums that agree.
"""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import LETTER, read_free_text
from deterministic_parser.schemas.invoice.alza.v0001.codes import fits
from deterministic_parser.schemas.invoice.alza.v0001.labels import CLEAR_LABELS, STATUS

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from deterministic_parser.document import Storable
    from deterministic_parser.schema import Document, Label, Text

# A label at the start of a line. One with a comma or a digit is the rest of a value.
SOME_LABEL = r"^[^:,0-9]{1,40}:(?=\s|$)"


class Entry(NamedTuple):
    """A label with its value, which can be empty."""

    label: Text
    printed: Text


class Field(NamedTuple):
    """Where a value belongs, and what tells it from any other text."""

    name: str
    label: Label
    # Without it, the value is a free text.
    convert: Callable[[str], Storable | None] | None = None
    # The usual form. Another one causes a warning, because a digit too many could touch the number.
    usual: str | None = None


class Reader(NamedTuple):
    """What all parts of the schema need: the document, and whether its language is unknown."""

    document: Document
    is_foreign: bool
    # The sentences that the layout is not known to have.
    unknown_messages: list[Text]

    def claim(self, text: Text, label: Label) -> bool:
        """Claims a label. In an unknown language its place says what it is, so any wording without a digit will do."""
        if self.is_foreign and not text.search("[0-9]"):
            return self.document.label_by_place(text, label)
        return self.document.label(text, label)

    def read_entry(self, entry: Entry, field: Field) -> bool:
        """Reads a label with its value, or neither if one of them is wrong, and tells whether there is a value."""
        printed = entry.printed
        if printed and not _fits(printed, field):
            return False
        if not self.claim(entry.label, field.label) or not printed:
            return False
        if field.convert is None:
            return self.read_text(field.name, [printed])
        self.document.data.read(field.name, printed, convert=field.convert)
        if field.usual:
            self.check_form(printed, field.usual, field.label.role)
        return True

    def check_form(self, number: Text, usual: str, role: str) -> None:
        """Warns about a number of another form, such as one of another country."""
        if not fits(usual, number.text):
            message = f'"{number.text}" does not have the usual form of this number: {role}.'
            self.document.warn("unusual_number", message, number)

    def read_text(self, name: str, lines: Sequence[Text]) -> bool:
        """Reads a free text, if every line has a letter and none has a label of the layout."""
        has_letters = all(line.search(LETTER) for line in lines)
        return has_letters and read_free_text(self.document, name, lines, clear=CLEAR_LABELS)

    def read_name(self, name: str, lines: Sequence[Text]) -> None:
        """Reads the lines of a name or an address."""
        if self.read_text(name, lines):
            STATUS.warn_about_lines(self.document, lines)

    def read_message(self, name: str, lines: Sequence[Text], known: Label) -> None:
        """Reads sentences without a label, and warns about those that are not known."""
        if self.read_text(name, lines):
            self.check_messages(lines, known)

    def check_messages(self, lines: Iterable[Text], known: Label) -> None:
        """Remembers each sentence that the layout is not known to have."""
        for line in lines:
            if not known.is_known(line.text):
                self.unknown_messages.append(line)

    def warn_about_messages(self) -> None:
        """Names all unknown sentences in one warning, because a document in an unknown language has several."""
        if self.unknown_messages:
            printed = ", ".join(f'"{line.text}"' for line in self.unknown_messages)
            message = f"Not known as sentences of the layout, so they may contradict the document: {printed}"
            self.document.warn("unknown_message", message, self.unknown_messages[0])

    def repeat(self, first: Text, other: Text) -> None:
        """Claims what a page repeats from the first one, if it is exactly the same."""
        if first.text == other.text:
            self.document.fixed_text(other, other.text)


def split_entry(line: Text) -> Entry | None:
    """Splits a line at the first colon, if a label can stand before it, in any language."""
    label = line.search(SOME_LABEL)
    return Entry(label, line.leave_out(label)) if label else None


def has_label(lines: Iterable[Text], labels: Iterable[Label]) -> bool:
    """Tells whether one of the labels stands anywhere in some lines."""
    wanted = tuple(labels)
    return any(line.find_words(label) for line in lines for label in wanted)


def _fits(printed: Text, field: Field) -> bool:
    if field.convert is None:
        return printed.search(LETTER) is not None
    return field.convert(printed.text) is not None
