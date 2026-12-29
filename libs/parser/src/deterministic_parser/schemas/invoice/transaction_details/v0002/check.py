"""Recognises the pages by the label of the paid amount, which is printed as large as the label itself."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE = "Transaction details"
# In units of the size of the label. In the later design, the amount is much larger.
AMOUNT_SIZE = 1.1
SPACE_BELOW = 2


def check(first_page: Text) -> bool:
    """Looks for the title, the label and the amount right below it."""
    label = first_page.find_words("Gross amount")
    if label is None or first_page.find_words(TITLE) is None:
        return False
    size = label.size
    bottom = label.bottom + SPACE_BELOW * size
    beside = first_page.within(left=label.left - 1, bottom=bottom)
    below = beside.within(top=label.bottom)
    return bool(below) and below.size <= AMOUNT_SIZE * size
