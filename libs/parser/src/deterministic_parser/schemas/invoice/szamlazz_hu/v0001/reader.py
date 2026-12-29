"""Claims labels and finds what stands behind them, also in a language that the schema does not know.

In a known language, every label must have a known wording. In an unknown one, the place says what a label is, and each
part of the schema asks for a second signal where a place alone is not enough.
"""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.codes import USUAL_PHONE
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import are_wrapped, join_word
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.labels import PHONE
from deterministic_parser.schemas.unusual_numbers import CODE_FORM, warn_about_form

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.frame import Lines

# A label in another language at the start of a line. One with a comma or a digit is the rest of a value.
SOME_LABEL = r"^[^:,0-9]{1,40}:(?=\s|$)"


class Entry(NamedTuple):
    """A label with its value, which can go on on the lines below it."""

    wording: Text
    # The value, one text for each line.
    parts: Lines
    # The value as one text, in which the words that did not fit on a line are whole again.
    joined: str


class Form(NamedTuple):
    """What tells the value of a label from any other text."""

    label: Label
    pattern: str
    # Of its column.
    width: float
    # In an unknown language, only a value that nothing else can be tells what its label is.
    certain: str = ".*"
    # A code has no space, so its lines belong together without one.
    is_code: bool = False

    def join(self, parts: Lines) -> str:
        """Puts the lines of a value together."""
        if self.is_code:
            return "".join(part.text for part in parts)
        return join_word(parts, self.width)

    def fits(self, joined: str, *, is_foreign: bool) -> bool:
        """Tells whether a value has this form."""
        if is_foreign and not fits(self.certain, joined):
            return False
        return fits(self.pattern, joined)


class Reader(NamedTuple):
    """What all parts of the schema need: the document, and whether its language is unknown."""

    document: Document
    is_foreign: bool

    def claim(self, text: Text | None, label: Label) -> bool:
        """Claims a label. In an unknown language its place says what it is, so any wording without a digit will do."""
        if self.is_foreign and text and not text.search("[0-9]"):
            return self.document.label_by_place(text, label)
        return self.document.label(text, label)

    def read_sentence(self, name: str, sentence: Text, label: Label) -> bool:
        """Claims a sentence of the layout and stores it as it is printed, because an unknown one can say anything."""
        is_claimed = self.claim(sentence, label)
        if is_claimed:
            self.document.data.derive(name, sentence.text)
        return is_claimed

    def repeat(self, first: Lines, others: Lines) -> None:
        """Claims what a page repeats from the first one, if it is exactly the same."""
        if [line.text for line in first] == [line.text for line in others]:
            for line in others:
                self.document.fixed_text(line, line.text)

    def split_last(self, lines: Lines, form: Form) -> tuple[Lines, Entry | None]:
        """Takes the last label with its value from the end of a block, if the value has the right form.

        Otherwise the block is returned as it is.
        """
        for place in reversed(range(len(lines))):
            wording = self._find_label(lines[place], form.label)
            if wording:
                entry = self._make_entry(wording, lines[place:], form)
                return (lines[:place], entry) if entry else (lines, None)
        return lines, None

    def split_above_last(self, lines: Lines, form: Form) -> tuple[Lines, Entry | None]:
        """Does the same as `split_last`. If the last line has a label but is no such value, it looks above that line.

        So the line is all that stays a leftover.
        """
        split = self.split_last(lines, form)
        last_label = [find_some_label(line) for line in lines[-1:]]
        if split[1] or not any(last_label):
            return split
        above = self.split_last(lines[:-1], form)
        return above if above[1] else split

    def split_first(self, lines: Lines, form: Form) -> Entry | None:
        """Splits a block at the label with which it starts, if all of the rest is the value."""
        wording = self._find_label(lines[0], form.label) if lines else None
        return self._make_entry(wording, lines, form) if wording else None

    def read_entry(self, name: str, entry: Entry | None, label: Label, usual: str = CODE_FORM) -> None:
        """Reads a number that has no line breaks of its own, and warns if its form is not the usual one."""
        if entry and self.claim(entry.wording, label):
            fields = self.document.data
            fields.read(name, *entry.parts, convert=lambda _: entry.joined)
            _check_form(self.document, entry, label, usual)

    def read_phone(self, entry: Entry | None) -> None:
        """Reads the phone of the seller, and warns if it has too few or too many digits."""
        if entry and self.claim(entry.wording, PHONE):
            self.document.data.read("seller_phone", *entry.parts)
            _check_form(self.document, entry, PHONE, USUAL_PHONE)

    def _make_entry(self, wording: Text, lines: Lines, form: Form) -> Entry | None:
        first, *others = lines
        beside = first.leave_out(wording)
        parts = [beside, *others] if beside else others
        joined = form.join(parts)
        fits_form = form.fits(joined, is_foreign=self.is_foreign)
        is_value = fits_form and are_wrapped(lines, form.width)
        return Entry(wording, parts, joined) if is_value else None

    def _find_label(self, line: Text, label: Label) -> Text | None:
        if self.is_foreign:
            return find_some_label(line)
        found = line.find_words(label)
        return found if found and found.left <= line.left else None


def fits(pattern: str, text: str) -> bool:
    """Tells whether a whole text has a form."""
    return re.fullmatch(f"(?s:{pattern})", text) is not None


def find_some_label(line: Text) -> Text | None:
    """Finds a text at the start of a line that may be a label, in any language."""
    return line.search(SOME_LABEL)


def _check_form(document: Document, entry: Entry, label: Label, usual: str) -> None:
    """Warns if the form of a number is not the usual one."""
    role = f"this number: {label.role}"
    warn_about_form(document, entry.parts[0], role, usual, entry.joined)
