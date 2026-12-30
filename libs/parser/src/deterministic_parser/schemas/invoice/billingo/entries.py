"""Reads small labels with a value behind them, such as those of the seller and the dates."""

from itertools import pairwise, product
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo import codes
from deterministic_parser.schemas.invoice.billingo.geometry import are_different, follows, is_text, is_wrapped, join

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence
    from datetime import date

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader

PAYMENT_METHOD = "payment_method"
BANK_NAME = "bank_name"
# In another language too. The originals have a space before some colons.
SOME_LABEL = "^[^:0-9]{1,60}:"


class RowStyle(NamedTuple):
    """The measures of the rows in one design."""

    label_size: float
    value_size: float
    # From the top of one row to the top of the next.
    distance: float
    # A label without a value beside it is smaller, so its top is lower.
    tolerance: float

    def is_next(self, before: Text, after: Text) -> bool:
        """Tells whether a line is where the row or the line below another one must be."""
        return follows(before, after, self.distance, tolerance=self.tolerance)

    def find_label(self, line: Text) -> Text | None:
        """Finds a small text with a colon at the start of a line."""
        label = line.search(SOME_LABEL)
        return label if label and is_text(label, self.label_size) else None

    def has_no_label(self, line: Text) -> bool:
        """Tells whether a line does not start with a label."""
        return self.find_label(line) is None

    def is_value(self, part: Text) -> bool:
        """Tells whether a text has the size of a value."""
        return is_text(part, self.value_size)


class Entry(NamedTuple):
    """A label with its value, which can go on on the lines below it."""

    label: Text
    # The value, one text for each line.
    parts: Lines
    # The whole lines.
    lines: Lines

    @property
    def joined(self) -> str:
        """The value of a code, which has no spaces at the ends of its lines."""
        return join(self.parts)


class Field(NamedTuple):
    """What tells the value of a label from any other text."""

    name: str
    label: Label
    # Turns the value into data, or into nothing if it has another form.
    parse: Callable[[Entry], str | date | None]
    # In an unknown language, only a value that nothing else can be tells what its label is.
    certain: str | None = None
    # If its form is not certain enough, the row directly above it has to be one of these.
    above: Sequence[str] = ()


def split_entries(lines: Lines, style: RowStyle, width: float) -> Sequence[Entry]:
    """Splits the rows of a column, or returns nothing if one of the lines is something else."""
    pairs = pairwise(lines)
    if not all(style.is_next(*pair) for pair in pairs):
        return ()
    entries: list[Entry] = []
    for line in lines:
        entry = _start_entry(line, style) or _continue_entry(entries, line, width)
        if entry is None:
            return ()
        entries.append(entry)
    parts = [part for entry in entries for part in entry.parts]
    return entries if all(map(style.is_value, parts)) else ()


def name_by_wording(entries: Sequence[Entry], fields: Sequence[Field]) -> Sequence[Field | None]:
    """Finds the known labels. If they are not in the usual order, nothing is certain."""
    names = [_find_known(entry, fields) for entry in entries]
    places = [fields.index(field) for field in names if field]
    is_ordered = places == sorted(set(places))
    return names if is_ordered else ()


def name_by_form(entries: Sequence[Entry], fields: Sequence[Field]) -> Sequence[Field | None]:
    """Names the rows by their order and the forms of their values, or nothing if one of them is not certain."""
    if not are_different(entry.label for entry in entries):
        return ()
    names: list[Field] = []
    rest = fields
    for entry in entries:
        above = names[-1].name if names else ""
        possible = [field for field in rest if _is_certain(entry, field, above)]
        if len(possible) != 1:
            return ()
        names.append(possible[0])
        rest = rest[rest.index(possible[0]) + 1 :]
    return names


def read_entries(reader: Reader, entries: Sequence[Entry], names: Sequence[Field | None]) -> None:
    """Reads each row whose name is certain and whose value has the right form."""
    for entry, field in zip(entries, names, strict=False):
        if field and _read_value(reader, entry, field):
            reader.claim(entry.label, field.label)


def parse_code(form: str, entry: Entry) -> str | None:
    """Understands a code, which is broken at the ends of its lines."""
    code = entry.joined
    return code if codes.is_code(form, code) else None


def parse_date(entry: Entry) -> date | None:
    """Understands a date."""
    return codes.parse_date(entry.joined)


def parse_words(separate: Iterable[Label], entry: Entry) -> str | None:
    """Understands words, which keep their line breaks. None of the separate labels stands in them."""
    wordings = [wording.rstrip(":") for label in separate for wording in label.wordings]
    pairs = product(entry.parts, wordings)
    found = [part.find_words(wording, any_case=True) for part, wording in pairs]
    words = join(entry.parts, "\n")
    return words if codes.is_words(words) and not any(found) else None


def warn_about_state(reader: Reader, entry: Entry, field: Field) -> None:
    """Warns about a way of payment such as "Already settled", and about a bank such as "Invoice void"."""
    if field.name == PAYMENT_METHOD:
        reader.status.warn_about_method(reader.document, *entry.parts)
    elif field.name == BANK_NAME:
        reader.status.warn_about_lines(reader.document, entry.parts)


def _start_entry(line: Text, style: RowStyle) -> Entry | None:
    label = style.find_label(line)
    if label is None:
        return None
    rest = line.leave_out(label)
    return Entry(label, [rest] if rest else [], [line])


def _continue_entry(entries: list[Entry], line: Text, width: float) -> Entry | None:
    """Takes the last entry out of the list and adds a line to it, if that one had no space on the line above."""
    if not entries:
        return None
    label, parts, lines = entries[-1]
    if not is_wrapped(lines[-1], line, width):
        return None
    entries.pop()
    return Entry(label, [*parts, line], [*lines, line])


def _find_known(entry: Entry, fields: Sequence[Field]) -> Field | None:
    wording = entry.label.text
    known = [field for field in fields if field.label.is_known(wording)]
    return known[0] if known else None


def _is_certain(entry: Entry, field: Field, above: str) -> bool:
    if field.certain is None:
        return field.label.is_known(entry.label.text)
    is_in_place = not field.above or above in field.above
    return is_in_place and codes.fits(field.certain, entry.joined)


def _read_value(reader: Reader, entry: Entry, field: Field) -> bool:
    found = field.parse(entry)
    # What cannot be read stays a leftover together with its label.
    if found is None:
        return False
    fields = reader.document.data
    fields.read(field.name, *entry.parts, convert=lambda _: found)
    warn_about_state(reader, entry, field)
    return True
