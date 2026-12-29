"""Finds the rows of the summary, which always have the same order."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.nav_online.v0001.frame import (
    FIELD_RIGHT,
    NEXT_IN_GROUP,
    NEXT_LINE,
    NEXT_ROW,
    RIGHT,
    follows,
    is_left,
    is_right,
    is_row,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.schema import Text

TITLE_LEFT = 133.48
ROW_LEFT = 134.23
GROUP_LEFT = 137.51
# The title, three rows, and the amount payable below its label.
FEWEST_LINES = 6
# Those with the net amount, the VAT and the gross amount.
ROWS = 3
# The lines below the groups.
END = 4


class SummaryRow(NamedTuple):
    """A label with an amount."""

    label: Text
    amount: Text


class Group(NamedTuple):
    """The VAT of one rate or code, and what the code means."""

    rate: Text
    amount: Text
    meaning: Text | None


class Groups(NamedTuple):
    """The groups below their heading, or neither if there is none. Without a clear list, the groups are missing."""

    heading: Text | None
    groups: Sequence[Group] | None


NOT_CLEAR = Groups(None, None)


class Summary(NamedTuple):
    """All parts of the summary."""

    title: Text
    # The net amount, the VAT, the gross amount and the amount payable.
    totals: Sequence[SummaryRow]
    # It stands above the groups, and is missing if there is none.
    heading: Text | None
    groups: Sequence[Group]

    def list_labels(self) -> Iterator[Text]:
        """Lists the labels."""
        yield self.title
        for row in self.totals:
            yield row.label
        if self.heading:
            yield self.heading


def find_title(lines: Sequence[Text]) -> int:
    """Returns the place of the line with the title, or the number of lines if there is none."""
    for place, line in enumerate(lines):
        if is_left(line, TITLE_LEFT):
            return place
    return len(lines)


def find_summary(lines: Sequence[Text]) -> Summary | None:
    """Finds the parts from the title on. If a row is missing or there is one more, nobody can tell what they are."""
    if len(lines) < FEWEST_LINES:
        return None
    # The end counts from the last line, because the number of the groups varies.
    title, net, *middle = lines[:-END]
    vat, gross, *end = lines[-END:]
    totals = [row for row in map(_split_row, (net, vat, gross)) if row]
    heading, groups = _find_groups(middle)
    if len(totals) != ROWS or groups is None:
        return None
    payable = SummaryRow(*end)
    totals.append(payable)
    if not _is_end(payable) or not _are_even(lines, groups):
        return None
    return Summary(title, totals, heading, groups)


def _split_row(line: Text, left: float = ROW_LEFT) -> SummaryRow | None:
    if not is_row(line.cells, left, FIELD_RIGHT):
        return None
    return SummaryRow(*line.cells)


def _has_no_meaning(groups: Sequence[Group]) -> bool:
    return bool(groups) and groups[-1].meaning is None


def _is_end(payable: SummaryRow) -> bool:
    are_right = [is_right(text, RIGHT) for text in payable]
    return all(are_right) and follows(*payable, NEXT_LINE)


def _find_groups(lines: Sequence[Text]) -> Groups:
    """Finds the heading and the groups below it. A line without an amount is the meaning of the code above it."""
    groups: list[Group] = []
    for line in lines[1:]:
        row = _split_row(line, GROUP_LEFT)
        if row:
            groups.append(Group(row.label, row.amount, None))
        elif _has_no_meaning(groups) and is_left(line, GROUP_LEFT):
            groups.append(groups.pop()._replace(meaning=line))
        else:
            return NOT_CLEAR
    if not lines:
        return Groups(None, ())
    heading = lines[0]
    if not groups or not is_left(heading, ROW_LEFT):
        return NOT_CLEAR
    return Groups(heading, groups)


def _are_even(lines: Sequence[Text], groups: Sequence[Group]) -> bool:
    """Tells whether every line above the last one is at its usual distance from the one before."""
    # The net total, the first group and each meaning are nearer to the line above them than other rows.
    near = [lines[1].top]
    near += [group.rate.top for group in groups[:1]]
    meanings = [group.meaning for group in groups if group.meaning]
    near += [meaning.top for meaning in meanings]
    for before, line in pairwise(lines[:-1]):
        step = NEXT_IN_GROUP if line.top in near else NEXT_ROW
        if not follows(before, line, step):
            return False
    return True
