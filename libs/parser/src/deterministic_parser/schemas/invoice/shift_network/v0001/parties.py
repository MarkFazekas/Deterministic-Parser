"""Reads the seller and the buyer, which stand below each other. The layout does not label their lines."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.shift_network.v0001.frame import BLOCK, LABELS, LINE
from deterministic_parser.schemas.invoice.shift_network.v0001.labels import BUYER, Labels, contains_label, is_labelled

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.shift_network.v0001.frame import Frame, Heading

# In units of the usual font size, from the top of one line to the top of the next.
TITLE_TO_SELLER = 13.38
# The space is larger if the seller has an address, which has another font than its name.
SELLER_TO_LABEL = (3.167, 3.244)
LABEL_TO_BUYER = 1.417
BUYER_TO_TABLE = 3.634


def read_parties(document: Document, labels: Labels, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads what is above and below the label of the buyer."""
    frame, title, _, header = heading
    label = _find_label(frame, lines)
    if label is None or not labels.claim(label, BUYER):
        return
    place = lines.index(label)
    seller = _Party("seller", lines[:place], TITLE_TO_SELLER, SELLER_TO_LABEL)
    below = lines[place + 1 :]
    buyer = _Party("buyer", below, LABEL_TO_BUYER, (BUYER_TO_TABLE,))
    seller.read(document, frame, title, label)
    buyer.read(document, frame, label, header)


def _find_label(frame: Frame, lines: Sequence[Text]) -> Text | None:
    """Finds the only line that starts where a label does."""
    found = [line for line in lines if frame.is_text(line, LABELS)]
    return found[0] if len(found) == 1 else None


class _Party(NamedTuple):
    """The lines between two others, and the distances from these."""

    name: str
    lines: Sequence[Text]
    distance_above: float
    distances_below: Sequence[float]

    def read(self, document: Document, frame: Frame, above: Text, below: Text) -> None:
        """Reads the party, if every line is where a line of it must be."""
        if not self.lines or not self._is_block(frame):
            return
        first = self.lines[0]
        last = self.lines[-1]
        is_below = frame.follows(above, first, self.distance_above)
        if is_below and frame.follows(last, below, *self.distances_below):
            document.data.read(self.name, *self.lines)
            self._warn_about_labels(document)

    def _warn_about_labels(self, document: Document) -> None:
        for line in filter(is_labelled, self.lines):
            message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
            document.warn("labelled_line_in_text", message, line)

    def _is_block(self, frame: Frame) -> bool:
        """Tells whether the lines stand right below each other and have no known label."""
        if any(map(contains_label, self.lines)):
            return False
        are_texts = [frame.is_text(line, BLOCK) for line in self.lines]
        pairs = pairwise(self.lines)
        are_near = [frame.follows(*pair, LINE) for pair in pairs]
        return all(are_texts) and all(are_near)
