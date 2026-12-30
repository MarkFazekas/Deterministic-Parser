"""Knows the places of the layout, in points, and tells whether a text stands at one of them."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

# The sizes tell the parts of the layout apart.
TITLE = 12
HEAD = 9
TERM = 7.8
TABLE = 6
PAYABLE = 8
FOOTNOTE = 7
NOTICE = 7.6
LEGAL = 5
SAME_SIZE = 0.1

# At the top of each page.
HEAD_LEFT = 28.75
HEAD_RIGHT = 565
HEAD_BOTTOM = 30
PAGE_MIDDLE = 297.2
SELLER_LEFT = 41
BUYER_LABEL_LEFT = 287.3
BUYER_LEFT = 324.5
# Between the seller and the buyer.
PARTY_GAP = 280
TEXT_LEFT = 38.2
TEXT_RIGHT = 557
RATE_LEFT = 148.75
VAT_LABEL_LEFT = 360.2
BASE_RIGHT = 283.65

# A browser moves each line to a whole pixel, and the program of the originals does not.
SAME_EDGE = 0.7
SAME_DISTANCE = 0.95
# The borders of the columns come from the middles of the headers, so they are less exact. A digit has 3.3 points.
SAME_COLUMN = 1.3
# A digit too many moves the middle by at least 1.7.
SAME_MIDDLE = 0.8
# The space of the font, in units of its size.
SPACE = 0.286
# How far before its edge the engine makes a cut, in the same units.
CUT_DISTANCE = 0.2


def is_near(edge: float, other: float, tolerance: float = SAME_EDGE) -> bool:
    """Tells whether two edges are at the same place."""
    return abs(edge - other) <= tolerance


def is_text(text: Text, size: float = TABLE) -> bool:
    """Tells whether this is one text of a size."""
    return bool(text) and text.is_single and is_near(text.size, size, SAME_SIZE)


def starts_at(text: Text, left: float, size: float = TABLE) -> bool:
    """Tells whether this is one text of a size with its left edge at a place."""
    return is_text(text, size) and is_near(text.left, left)


def ends_at(text: Text, right: float, size: float = TABLE) -> bool:
    """Tells whether this is one text of a size with its right edge at a place."""
    return is_text(text, size) and is_near(text.right, right)


def ends_column(text: Text, right: float) -> bool:
    """Tells whether this is a value at the right edge of a column of the table."""
    return is_text(text) and is_near(text.right, right, SAME_COLUMN)


def find_middle(text: Text) -> float:
    """Returns the middle between the left and the right edge."""
    return (text.left + text.right) / 2


def is_centered(text: Text, middle: float, size: float = TABLE) -> bool:
    """Tells whether this is one text of a size around a place."""
    return is_text(text, size) and is_near(find_middle(text), middle, SAME_MIDDLE)


def follows(before: Text, after: Text, distance: float) -> bool:
    """Tells whether the second line stands below the first one at a distance, from top to top, on the same page."""
    is_near_enough = is_near(after.top, before.top + distance, SAME_DISTANCE)
    return before.page == after.page and is_near_enough


def take_run(lines: Sequence[Text], distance: float) -> Sequence[Text]:
    """Takes the lines from the first one on that follow each other at a distance."""
    run = list(lines[:1])
    for line in lines[1:]:
        if not follows(run[-1], line, distance):
            break
        run.append(line)
    return run


def can_go_on(before: Text, after: Text, width: float) -> bool:
    """Tells whether a line can be the rest of the one above it, in a text that has a width.

    It cannot if its first word had space there. The real width can be a little smaller than the one that is found.
    """
    word = after.search(r"^\S+") or after
    space = SPACE * before.size
    needed = sum(map(_measure, (before, word)), space)
    return needed > width - SAME_EDGE


def _measure(text: Text) -> float:
    return text.right - text.left


def cut(line: Text, borders: Iterable[float]) -> Sequence[Text] | None:
    """Cuts a line at the borders of columns, or not at all if a text crosses one of them."""
    parts = []
    rest = line
    for border in borders:
        before, after = rest.cut_before(border + CUT_DISTANCE * line.size)
        count = sum(len(part.indexes) for part in (before, after))
        if count < len(rest.indexes):
            return None
        parts.append(before)
        rest = after
    return [*parts, rest]
