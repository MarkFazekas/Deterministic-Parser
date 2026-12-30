"""Recognises the documents by their places, in any language."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.tensoft.v0001.frame import BOLD, LARGE, LEFT, is_centered, starts_at

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE_MIDDLE = 298
TITLE_BOTTOM = 56
BUYER_LEFT = 303.4
LABELS_BOTTOM = 70


def check(first_page: Text) -> bool:
    """Looks for the title in the middle, and for the labels of the two parties below it."""
    return find_title(first_page) is not None and find_party_labels(first_page) is not None


def find_title(page: Text) -> Text | None:
    """Finds the title, which is the only text above the boxes."""
    cells = page.within(bottom=TITLE_BOTTOM).cells
    return next((cell for cell in cells if is_centered(cell, TITLE_MIDDLE, LARGE)), None)


def find_party_labels(page: Text) -> tuple[Text, Text] | None:
    """Finds the labels of the seller and the buyer, each at the left edge of its box."""
    cells = page.within(top=TITLE_BOTTOM, bottom=LABELS_BOTTOM).cells
    seller = [cell for cell in cells if starts_at(cell, LEFT, BOLD)]
    buyer = [cell for cell in cells if starts_at(cell, BUYER_LEFT, BOLD)]
    # There is one line, so an edge has at most one text.
    return (seller[0], buyer[0]) if seller and buyer else None
