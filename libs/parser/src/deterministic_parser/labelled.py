"""Separates a label from the value that stands behind it on the same line."""

from functools import partial
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Container, Iterable, Sequence

    from deterministic_parser.label import Label
    from deterministic_parser.text import Text

# Such as ": 17", whose colon belongs to the label, and "17 Fax: 23", which has a second label that nobody knows. Not
# such as "10: 30", "https://shop.example" and "c/o: Sam".
UNCLEAR_COLON = r"^:|(?<![0-9])(?<![cC]/[oO]):(?=\s|$)"


class Labelled(NamedTuple):
    """A line that starts with a known label."""

    label: Label
    # The label as it is printed. It is not claimed yet.
    wording: Text
    # What stands behind the label; it is empty if nothing does, and missing if it is not certain that it is one value.
    rest: Text | None


def split_label(line: Text, wanted: Container[Label], declared: Sequence[Label]) -> Labelled | None:
    """Splits a line if it starts with a wanted label; all declared ones tell where the value may end."""
    starts = _find_starts(line, declared)
    # The longest one counts, so that "Order number" is never taken for "Order".
    lengths = [len(wording.indexes) for _, wording in starts]
    length = max(lengths, default=0)
    for label, wording in starts:
        is_longest = len(wording.indexes) == length
        if is_longest and label in wanted and label.is_known(wording.text):
            return Labelled(label, wording, _find_value(line, wording, declared))
    return None


def has_label(text: Text, labels: Iterable[Label]) -> bool:
    """Tells whether a text has one of the labels anywhere, in upper or lower case."""
    find = partial(text.find_words, any_case=True)
    return any(map(find, labels))


def _find_starts(line: Text, labels: Sequence[Label]) -> list[tuple[Label, Text]]:
    """Finds the labels with which a line starts, in upper or lower case."""
    starts = []
    for label in labels:
        found = line.find_words(label, any_case=True)
        if found and found.indexes[0] == line.indexes[0]:
            starts.append((label, found))
    return starts


def _find_value(line: Text, wording: Text, labels: Sequence[Label]) -> Text | None:
    rest = line.leave_out(wording)
    if not rest:
        return rest
    # A wide gap can also be that to a text that stands beside an empty field.
    if len(line.cells) != 1 or not rest.is_single:
        return None
    if rest.search(UNCLEAR_COLON) or has_label(rest, labels):
        return None
    return rest
