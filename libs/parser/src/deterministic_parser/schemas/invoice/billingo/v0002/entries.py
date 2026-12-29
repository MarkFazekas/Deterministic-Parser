"""Reads small labels with a value behind them, such as those of the seller and the dates."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.v0002.codes import fits
from deterministic_parser.schemas.invoice.billingo.v0002.frame import (
    TINY,
    are_different,
    follows,
    is_text,
    is_wrapped,
    join,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from datetime import date

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.v0002.frame import Lines
    from deterministic_parser.schemas.invoice.billingo.v0002.reader import Reader

# In another language too. The originals have a space before some colons.
SOME_LABEL = "^[^:0-9]{1,60}:"
ROW = 12.4
# It depends on the letters, and a label without a value beside it is smaller, so its top is lower.
ROW_TOLERANCE = 3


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


def find_label(line: Text) -> Text | None:
    """Finds a small text with a colon at the start of a line."""
    label = line.search(SOME_LABEL)
    return label if label and is_text(label, TINY) else None


def split_entries(lines: Lines, size: float, width: float) -> Sequence[Entry]:
    """Splits the rows of a column with values of a size, or returns nothing if one of the lines is something else."""
    if not all(_is_next_row(*pair) for pair in pairwise(lines)):
        return ()
    entries: list[Entry] = []
    for line in lines:
        entry = _start_entry(line) or _continue_entry(entries, line, width)
        if entry is None:
            return ()
        entries.append(entry)
    parts = [part for entry in entries for part in entry.parts]
    return entries if all(is_text(part, size) for part in parts) else ()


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


def _is_next_row(before: Text, after: Text) -> bool:
    return follows(before, after, ROW, tolerance=ROW_TOLERANCE)


def _start_entry(line: Text) -> Entry | None:
    label = find_label(line)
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
    return is_in_place and fits(field.certain, entry.joined)


def _read_value(reader: Reader, entry: Entry, field: Field) -> bool:
    found = field.parse(entry)
    # What cannot be read stays a leftover together with its label.
    if found is None:
        return False
    fields = reader.document.data
    fields.read(field.name, *entry.parts, convert=lambda _: found)
    return True
