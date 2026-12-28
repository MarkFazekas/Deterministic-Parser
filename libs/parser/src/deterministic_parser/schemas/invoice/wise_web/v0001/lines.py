"""Takes the lines of a text that a user has typed, and nothing that only stands beside it."""

from math import inf
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# The widest gap that a line may have at its start or in it, in units of the font size. Three spaces are narrower.
WIDEST_GAP = 1


def take_lines(text: Text, left: float, right: float = inf) -> list[Text]:
    """Takes the lines that are a single text, which starts at the left edge of the column.

    A user can type tabs or many spaces into any text. On the page, such a gap looks the same as the one to a stamp or
    a note that somebody has added beside the text: the parser knows only the places of the letters, and a tab leaves
    nothing else in the file. So a line with a wide gap is left out, instead of joining what may be two texts.
    """
    taken = []
    for line in text.take_column_lines(left=left, right=right):
        gap = (line.left - left) / line.size
        if gap <= WIDEST_GAP:
            taken.append(line)
    return taken
