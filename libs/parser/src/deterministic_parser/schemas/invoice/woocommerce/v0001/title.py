"""Finds the title."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame

TITLE_SIZE = 16
TITLE_PLACE = -3.4


def find_title(frame: Frame, above: Text) -> Text | None:
    """Finds the only line in large letters."""
    left = frame.place(TITLE_PLACE)
    titles = [line for line in above.lines if frame.is_text(line, left, TITLE_SIZE)]
    return titles[0] if len(titles) == 1 else None
