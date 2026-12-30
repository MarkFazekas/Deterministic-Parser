"""Recognises the documents by their places, in any language."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# The colons between the labels and the values of the head stand below each other, far from both.
COLONS = "\n".join(":" * 5)
LEFT = 426
RIGHT = 433
TOP = 100
BOTTOM = 170


def check(first_page: Text) -> bool:
    """Looks for the column of the colons, which no other layout has at this place."""
    column = first_page.within(left=LEFT, right=RIGHT, top=TOP, bottom=BOTTOM)
    return column.text == COLONS
