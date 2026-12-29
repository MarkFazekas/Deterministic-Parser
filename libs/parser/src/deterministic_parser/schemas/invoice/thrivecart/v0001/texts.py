"""Reads the texts without labels of their own."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.thrivecart.v0001.labels import CLEAR_LABELS

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Lines

# These are normal words, unless the rest of the label or a value follows.
OTHER_LABELS = r"(?i:(?:^|\s)(?:invoice:?\s[0-9]|total\s\(|paid\svia\s)|^(?:invoice|total|description)$)"
# Such as "VAT ID: 17", and not such as "c/o: Sam".
UNKNOWN_LABEL = r"^(?![cC]/[oO]:)[^\W\d][^:]*:(?=\s|$)"


def has_label(text: Text) -> bool:
    """Tells whether a text has a label of the layout anywhere. Then nobody knows whether it is only one text."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)


def _has_any_label(line: Text) -> bool:
    return has_label(line) or line.search(OTHER_LABELS) is not None


def read_block(document: Document, name: str, lines: Lines) -> None:
    """Reads a name with an address. A line with an unknown label is a part of it, but causes a warning."""
    if any(map(_has_any_label, lines)):
        return
    document.data.read(name, *lines)
    for line in lines:
        if line.search(UNKNOWN_LABEL):
            message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
            document.warn("labelled_line_in_text", message, line)
