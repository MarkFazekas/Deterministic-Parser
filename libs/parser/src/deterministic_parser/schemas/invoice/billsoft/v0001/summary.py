"""Finds what stands below the items: a table with the amounts of each VAT rate, the total and a closing note."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Field, split_field
from deterministic_parser.schemas.invoice.billsoft.v0001.frame import (
    FOOT_LEFT,
    PAYABLE_RIGHT,
    WORDS,
    WORDS_RIGHT,
    are_below,
    ends_at,
    follows,
    split_cells,
    starts_at,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import SUMMARY_COLUMNS

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

# From the top of one line to the top of the next.
FROM_ROW = 25.9
# If there are no items above it.
FROM_HEADER = 29.25
TO_GROUP = 12.6
NEXT_GROUP = 10.9
# Below the thick line, which only the last row has above it.
TO_TOTAL = 12.5
TO_TOTAL_WITHOUT_GROUPS = 14.25
TO_PAYABLE = 22.1
TO_WORDS = 12.1
TO_CLOSING = 15.6


# The table starts to the right of this, and no line of an item does.
HIGHEST_LEFT = 200


class Amounts(NamedTuple):
    """A row: a rate, a code or the label of the total, and three amounts."""

    name: Text
    net: Text
    vat: Text
    gross: Text


class Summary(NamedTuple):
    """All parts below the items."""

    header: Sequence[Text]
    groups: Sequence[Amounts]
    total: Amounts
    payable: Field
    words: Text | None
    closing: Text | None

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that may be labels."""
        yield from (*self.header, self.total.name, self.payable.label)
        yield from filter(None, (self.words, self.closing))


def find_header(lines: Sequence[Text]) -> int:
    """Returns the place of the header, which is the first line with four cells, or the number of lines."""
    for place, line in enumerate(lines):
        cells = split_cells(line) if line.left > HIGHEST_LEFT else ()
        if len(cells) == len(SUMMARY_COLUMNS):
            return place
    return len(lines)


def find_summary(above: Text, distance: float, lines: Sequence[Text]) -> Summary | None:
    """Finds the parts from the header on. If one is missing or stands elsewhere, nobody can tell what they are."""
    if not lines or not follows(above, lines[0], distance):
        return None
    header = split_cells(lines[0])
    rows = _find_rows(header, lines[1:])
    if not rows or not _are_even(header, rows):
        return None
    *groups, total = rows
    rest = lines[len(rows) + 1 :]
    payable = _find_payable(total, rest)
    if payable is None:
        return None
    words = _find_words(rest[0], rest[1:])
    closing = _find_closing(words, rest[2:]) if words else None
    return Summary(header, groups, total, payable, words, closing)


def _find_payable(total: Amounts, lines: Sequence[Text]) -> Field | None:
    """Finds the amount payable below the total."""
    if not lines or not follows(total.name, lines[0], TO_PAYABLE):
        return None
    payable = lines[0]
    return split_field(payable) if ends_at(payable, PAYABLE_RIGHT) else None


def _find_rows(header: Sequence[Text], lines: Sequence[Text]) -> Sequence[Amounts]:
    rows: list[Amounts] = []
    if not are_below(header, header):
        return rows
    for line in lines:
        cells = split_cells(line)
        if not are_below(cells, header):
            break
        rows.append(Amounts(*cells))
    return rows


def _are_even(header: Sequence[Text], rows: Sequence[Amounts]) -> bool:
    """Tells whether the rows have their usual distances. A thick line stands above the last one, which is the total."""
    *groups, total = rows
    if not groups:
        return follows(header[0], total.name, TO_TOTAL_WITHOUT_GROUPS)
    names = [group.name for group in groups]
    are_near = [follows(*pair, NEXT_GROUP) for pair in pairwise(names)]
    is_first_near = follows(header[0], groups[0].name, TO_GROUP)
    is_last_near = follows(groups[-1].name, total.name, TO_TOTAL)
    return is_first_near and is_last_near and all(are_near)


def _find_words(payable: Text, lines: Sequence[Text]) -> Text | None:
    """Finds the total in words, right below the amount payable."""
    words = lines[0] if lines else None
    if words is None or not follows(payable, words, TO_WORDS):
        return None
    return words if ends_at(words, WORDS_RIGHT, WORDS) else None


def _find_closing(words: Text, lines: Sequence[Text]) -> Text | None:
    """Finds the closing note. One that goes on on another line stays a leftover, because no real document has it."""
    note = lines[0] if lines else None
    if note is None or not follows(words, note, TO_CLOSING):
        return None
    return note if starts_at(note, FOOT_LEFT) else None
