"""Reads the texts without labels of their own."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import BLOCK_LABELS, CLEAR_LABELS

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Lines

NUMBER_LABEL = r"(?i:invoice\s(?:no|nr|number)\b)"
# As in "Sam Invoice 7" and "Sam Total $7", or with the code of a currency in brackets. Not in "Sam Total, 7 Hut Lane".
WORD_WITH_VALUE = r"(?i:invoice|total|subtotal)[^\w.,@'-]\W{0,3}(?:[0-9]|[A-Z]{3}\))"
# No address has the sign of a currency, as in "Sam Total,$7.00".
WORD_WITH_CURRENCY = r"(?i:total|subtotal)\b[^\w@]*[$\u00a2-\u00a5\u20a0-\u20cf]"
LABEL_BEHIND_WORDS = rf"(?<=\w)\W+(?:{NUMBER_LABEL}|{WORD_WITH_VALUE}|{WORD_WITH_CURRENCY})"
# With a digit behind it, `read_free_text` reads the line and warns. Without one, the number may be in the next line.
LABEL_WITHOUT_NUMBER = rf"^\W*{NUMBER_LABEL}(?!.*[0-9])"
OTHER_LABEL = f"{LABEL_BEHIND_WORDS}|{LABEL_WITHOUT_NUMBER}"


def has_label(text: Text) -> bool:
    """Tells whether a text has a label of the layout anywhere. Then nobody knows whether it is only one text."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)


def read_block(document: Document, name: str, lines: Lines) -> None:
    """Reads a name with an address, or leaves all of it.

    The number and the total stand just beside and below these blocks, so they may have come into a line, as in
    "Sam Total $7". Therefore a usual word with a value counts behind other words too, which it does not in
    `read_free_text`.
    """
    if not any(line.search(OTHER_LABEL) for line in lines):
        read_free_text(document, name, lines, clear=BLOCK_LABELS)
