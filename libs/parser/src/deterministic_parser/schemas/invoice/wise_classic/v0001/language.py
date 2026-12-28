"""Knows where a label can be, which together tell the language of the document."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.wise_classic.v0001.words import split_at_gaps

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.wise_classic.v0001.header import Header
    from deterministic_parser.schemas.invoice.wise_classic.v0001.pages import Parts


def list_possible_labels(frame: Frame, header: Header, parts: Parts) -> list[Text]:
    """Lists every text of the document that may be a label."""
    printed = [header.title, *header.labels, *header.ends]
    for lines in (parts.above, *parts.table, parts.closing):
        # Apart from the title and the header, all labels are smaller than the other text.
        words = [part for line in lines for part in split_at_gaps(line)]
        printed.extend(filter(frame.is_small, words))
    return printed
