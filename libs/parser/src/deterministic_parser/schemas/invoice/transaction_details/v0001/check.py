"""Recognises the pages by the label of the paid amount, which is printed much larger than the label itself."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLES = ("Transaction details", "Invoice")
# In units of the size of the label. Older designs of the page have the same labels, but a smaller amount.
AMOUNT_SIZE = 1.6
SPACE_BELOW = 3


def check(first_page: Text) -> bool:
    """Looks for one of the titles, the label and the large amount below it."""
    label = first_page.find_words("Gross amount")
    if label is None or not any(map(first_page.find_words, TITLES)):
        return False
    size = label.size
    bottom = label.bottom + SPACE_BELOW * size
    beside = first_page.within(left=label.left - 1, bottom=bottom)
    below = beside.within(top=label.bottom)
    return bool(below) and below.size >= AMOUNT_SIZE * size
