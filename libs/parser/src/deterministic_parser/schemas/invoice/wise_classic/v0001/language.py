"""Tells whether a document is in a language that the schema does not know."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.wise_classic.v0001.words import split_at_gaps

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Label
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.wise_classic.v0001.header import Header
    from deterministic_parser.schemas.invoice.wise_classic.v0001.pages import Parts


def is_foreign(frame: Frame, header: Header, parts: Parts, labels: Iterable[Label]) -> bool:
    """Tells whether not a single label in the whole document is known.

    One known label is enough for the known language, and then an unknown wording means something else.
    """
    printed = [header.title, *header.labels, *header.ends]
    for lines in (parts.above, *parts.table, parts.closing):
        # Apart from the title and the header, all labels are smaller than the other text.
        words = [part for line in lines for part in split_at_gaps(line)]
        printed.extend(filter(frame.is_small, words))
    wordings = {text.text for text in printed}
    return not any(label.resembles(wording) for label in labels for wording in wordings)
