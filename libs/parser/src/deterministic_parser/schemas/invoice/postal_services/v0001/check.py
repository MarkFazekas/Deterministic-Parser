"""Recognises the documents by the corner at the top right, in any language."""

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

# A word, and below it a word with the number of the page, such as "Original" and "Page 1/2".
CORNER = re.compile(r"[^\W\d]+\n[^\W\d]+ ?1/[1-9][0-9]*")
LEFT = 480
TOP = 95
BOTTOM = 125
# Both lines end here. The left margin is much narrower.
RIGHT = 554.7
MARGIN = 7.2
TOLERANCE = 1


def check(first_page: Text) -> bool:
    """Looks for the two lines in the corner, and for the narrow margin at the left."""
    corner = first_page.within(left=LEFT, top=TOP, bottom=BOTTOM)
    if CORNER.fullmatch(corner.text) is None:
        return False
    is_corner = abs(corner.right - RIGHT) <= TOLERANCE
    return is_corner and abs(first_page.left - MARGIN) <= TOLERANCE
