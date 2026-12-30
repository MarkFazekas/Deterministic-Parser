"""Knows the places of the layout, in points, and tells whether a text stands at one of them."""

from itertools import pairwise
from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

LEFT = 34.1
# The four sizes tell the parts of the layout apart.
LARGE = 14.46
RAISED = 10.4
BOLD = 8.37
USUAL = 7.87
SAME_SIZE = 0.15

SAME_EDGE = 0.7
# From the baseline of one line to that of the next. A browser puts each line on a grid of 0.75, so a distance varies.
# The next larger distance of the layout differs by about half a line.
LINE = 9.9
SAME_DISTANCE = 1.3
# From the top of a letter to its baseline, and the space between two words, as parts of the size.
ASCENT = 0.79
SPACE = 0.278
# How much narrower than its place a full line can be measured.
SLACK = 0.5


def is_text(text: Text, size: float) -> bool:
    """Tells whether this is one text of a size."""
    if not text or not text.is_single:
        return False
    return abs(text.size - size) <= SAME_SIZE


def starts_at(text: Text, left: float, size: float) -> bool:
    """Tells whether this is one text of a size with its left edge at a place."""
    distance = abs(text.left - left) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def ends_at(text: Text, right: float, size: float) -> bool:
    """Tells whether this is one text of a size with its right edge at a place."""
    distance = abs(text.right - right) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def is_centered(text: Text, middle: float, size: float) -> bool:
    """Tells whether this is one text of a size around a place."""
    distance = abs(measure_middle(text) - middle) if text else inf
    return distance <= SAME_EDGE and is_text(text, size)


def measure_middle(text: Text) -> float:
    """Measures where the middle of a text is."""
    return (text.left + text.right) / 2


def measure_width(text: Text) -> float:
    """Measures how wide a text is."""
    return text.right - text.left


def measure_step(above: Text, below: Text) -> float:
    """Measures from the baseline of one line to that of another one, which can have another size."""
    if above.page != below.page:
        return inf
    raised = ASCENT * (below.size - above.size)
    return below.top - above.top + raised


def follows(above: Text, below: Text, distance: float = LINE) -> bool:
    """Tells whether the second line stands at a distance below the first one."""
    return abs(measure_step(above, below) - distance) <= SAME_DISTANCE


def goes_on(above: Text, below: Text, width: float) -> bool:
    """Tells whether the second line can be the rest of the first one, in a place of this width.

    The program breaks a text only where the next word has no room. So a line that had room for it ends its text, and the
    line below is another one. A word that is wider than the place is broken anywhere.
    """
    word = below.search(r"^[^\s-]+-?|^-")
    if word is None or not follows(above, below):
        return False
    space = SPACE * above.size
    needed = measure_width(above) + space + measure_width(word)
    return needed > width - SLACK


def is_one_text(lines: Sequence[Text], width: float) -> bool:
    """Tells whether each line can be the rest of the one above it."""
    return all(goes_on(*pair, width) for pair in pairwise(lines))
