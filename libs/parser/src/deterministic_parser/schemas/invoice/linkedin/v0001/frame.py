"""Knows the places and the distances of the layout, which are the same in all invoices. All are in points."""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

TITLE_SIZE = 16
SUMMARY_SIZE = 14
SMALL_SIZE = 10
USUAL_SIZE = 12
SAME_SIZE = 0.2
SAME_EDGE = 0.35
# A browser rounds the height of each line to a pixel, so the distances differ a little.
SAME_HEIGHT = 1
# From the top of one line to the top of the next one of the same text.
LINE = 14.6
# The same between two paragraphs of a description, or between the two of the footer.
PARAGRAPH = 22.2
# Two texts in neighbouring columns are certainly two if they are this far apart, which is wider than a space.
COLUMN_GAP = 4.8


def is_near(edge: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two edges are at the same place."""
    return abs(edge - other) <= tolerance


def is_text(text: Text, left: float, size: float = USUAL_SIZE) -> bool:
    """Tells whether this is a single text of a size that starts at an edge."""
    if not text or not text.is_single:
        return False
    return is_near(text.left, left) and is_near(text.size, size, SAME_SIZE)


def is_below(before: Text, after: Text, distance: float, tolerance: float = SAME_HEIGHT) -> bool:
    """Tells whether a line stands at a distance below another one on the same page."""
    is_same_page = before.page == after.page
    return is_same_page and is_near(after.top - before.top, distance, tolerance)


def split_paragraphs(lines: Lines, distance: float = LINE) -> list[list[Text]]:
    """Splits lines where they are not as far apart as two lines of the same text."""
    paragraphs = [[line] for line in lines[:1]]
    for before, line in pairwise(lines):
        if is_below(before, line, distance):
            paragraphs[-1].append(line)
        else:
            paragraphs.append([line])
    return paragraphs
