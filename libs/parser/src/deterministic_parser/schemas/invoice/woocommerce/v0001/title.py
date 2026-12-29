"""Finds the title, and knows the English titles of other documents."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.woocommerce.v0001.frame import Frame

TITLE_SIZE = 16
TITLE_PLACE = -3.4
OTHER_WORDS = (
    "credit",
    "debit",
    "memo",
    "note",
    "quotation",
    "quote",
    "estimate",
    "offer",
    "order",
    "receipt",
    "pro[ -]?forma",
    "reminder",
    "statement",
    "refund",
    "delivery",
    "packing",
    "draft",
    "canceled",
    "cancelled",
)
OTHER_DOCUMENT = rf"(?i)\b(?:{'|'.join(OTHER_WORDS)})\b"


def find_title(frame: Frame, above: Text) -> Text | None:
    """Finds the only line in large letters."""
    left = frame.place(TITLE_PLACE)
    titles = [line for line in above.lines if frame.is_text(line, left, TITLE_SIZE)]
    return titles[0] if len(titles) == 1 else None


def is_other_document(title: Text) -> bool:
    """Tells whether the title says in English that this is no invoice, such as "CREDIT NOTE"."""
    return title.search(OTHER_DOCUMENT) is not None
