"""Knows the places of the layout and measures the distances in it.

All lengths are in points. The layout has one scale and one paper, and its PDFs have the same distances up to about half
a point, whoever made them.
"""

from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import ITEM_TOTAL, PRICE, VAT
from deterministic_parser.schemas.money import SIGN

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

    Lines = Sequence[Text]

# The size of almost every text.
USUAL_SIZE = 9.4
HEADER_SIZE = 11.25
SAME_SIZE = 0.2
TOLERANCE = 0.8
# From the top of one line to the top of the next. Browsers move lines to whole pixels.
LINE_TOLERANCE = 0.9
HEADER_LEFT = 48
HEADER_RIGHT = 547.4
HEADER_CELLS = 5
# Every sign of a currency has this width in the font, as a part of its size. Some PDFs state none.
SIGN_WIDTH = 0.556
NO_WIDTH = 0.1
# The usual gap between two words, as a part of the font size.
WORD_GAP = 0.278
# A line can also end behind a hyphen.
FIRST_WORD = r"^(?:[^\s-]+-?|-)"


def is_near(edge: float, other: float, tolerance: float = TOLERANCE) -> bool:
    """Tells whether two edges are at the same place."""
    return abs(edge - other) <= tolerance


def start_at(lines: Lines, edge: float) -> bool:
    """Tells whether each line starts at an edge."""
    return all(is_near(line.left, edge) for line in lines)


def is_text(text: Text, size: float = USUAL_SIZE) -> bool:
    """Tells whether this is a single text of a size."""
    return bool(text) and text.is_single and is_near(text.size, size, SAME_SIZE)


def follows(before: Text, after: Text, distance: float) -> bool:
    """Tells whether a line stands at a distance below another one on the same page."""
    is_same_page = before.page == after.page
    return is_same_page and is_near(after.top - before.top, distance, LINE_TOLERANCE)


def is_block(lines: Lines, distance: float) -> bool:
    """Tells whether the lines are single texts of the usual size that follow each other at a distance."""
    are_even = [follows(*pair, distance) for pair in pairwise(lines)]
    return all(map(is_text, lines)) and all(are_even)


def measure_missing(text: Text) -> float:
    """Measures what a text lacks at its right edge, because its currency sign states no width."""
    sign = text.search(SIGN)
    if sign is None or sign.right - sign.left > NO_WIDTH:
        return 0
    return SIGN_WIDTH * text.size


def measure_width(text: Text) -> float:
    """Measures the width with which the layout counted."""
    return text.right - text.left + measure_missing(text)


def end_at(lines: Lines, edge: float) -> bool:
    """Tells whether each line ends at an edge."""
    ends = [line.right + measure_missing(line) for line in lines]
    return all(is_near(end, edge) for end in ends)


def is_wrapped(before: Text, after: Text, width: float) -> bool:
    """Tells whether a line had no space for the first word of the next one."""
    word = after.search(FIRST_WORD)
    # Behind a hyphen, there is no gap.
    gap = 0 if before.text.endswith("-") else WORD_GAP * before.size
    if word is None:
        return False
    return measure_width(before) + gap > width - measure_width(word)


def are_wrapped(lines: Lines, width: float) -> bool:
    """Tells whether each line goes on because it was full."""
    return all(is_wrapped(*pair, width) for pair in pairwise(lines))


def find_header(page: Text) -> Text | None:
    """Finds the line with the headers of the table."""
    return next(filter(_is_header, page.lines), None)


def _is_header(line: Text) -> bool:
    cells = line.cells
    if len(cells) != HEADER_CELLS:
        return False
    _, _, *amounts = cells
    known = zip((PRICE, VAT, ITEM_TOTAL), amounts, strict=True)
    are_known = [label.is_known(cell.text) for label, cell in known]
    if not all(are_known):
        return False
    are_texts = all(is_text(cell, HEADER_SIZE) for cell in cells)
    return are_texts and is_near(line.left, HEADER_LEFT) and is_near(line.right, HEADER_RIGHT)
