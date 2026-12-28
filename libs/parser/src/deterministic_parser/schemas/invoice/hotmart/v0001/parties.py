"""Reads the seller, and the buyer below it. Their first lines have no labels."""

import re
from itertools import pairwise, product
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.frame import (
    BUYER_START,
    CONTENT_END,
    LEFT,
    LINE,
    SELLER_END,
    USUAL,
)
from deterministic_parser.schemas.invoice.hotmart.v0001.labels import (
    BUYER,
    BUYER_VAT,
    EMAIL,
    SELLER_VAT,
    has_label,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance, Frame, Heading
    from deterministic_parser.schemas.invoice.hotmart.v0001.labels import Language

TITLE_TO_SELLER: Distance = (53.2, 57.2)
# Between the label of the buyer and the first line.
LABEL_END = 62


class Mark(NamedTuple):
    """A label inside a block, with its pattern at the start of a line, and the pattern of what can follow it."""

    name: str
    label: Label
    pattern: str
    text: str


class Layout(NamedTuple):
    """What tells one of the two blocks from the other."""

    name: str
    marks: tuple[Mark, ...]
    width: float


class Part(NamedTuple):
    """The lines of a field. The name and the address have no mark."""

    name: str
    lines: list[Text]
    mark: Mark | None = None
    label: Text | None = None

    @property
    def text(self) -> str:
        """The lines as one text."""
        return "\n".join(line.text for line in self.lines)

    @property
    def has_value(self) -> bool:
        """Tells whether this text can belong to its label."""
        pattern = self.mark.text if self.mark else ".*"
        return re.fullmatch(pattern, self.text) is not None


SELLER_LAYOUT = Layout(
    "seller",
    (Mark("seller_vat_number", SELLER_VAT, r"^VAT\s?#", r"\S[\s\S]*"),),
    SELLER_END - LEFT,
)
BUYER_LAYOUT = Layout(
    "buyer",
    (
        # A long address is broken anywhere.
        Mark("buyer_email", EMAIL, "^E-Mail:", r"[^ @]+@[^ @]+"),
        # A country, and a number that is long enough to be no part of an address and has a digit.
        Mark("buyer_vat_number", BUYER_VAT, r"^VAT(?=\s|$)", "[A-Z]{2} ?(?=[A-Z]*[0-9])[0-9A-Z]{6,}"),
    ),
    CONTENT_END - BUYER_START - 1,
)


def find_buyer(frame: Frame, lines: Sequence[Text]) -> int | None:
    """Returns the place of the line with the label of the buyer, the last one that starts at the left edge."""
    starts = [line for line in lines if frame.is_at(line.left, LEFT)]
    return lines.index(starts[-1]) if starts else None


def find_labels(frame: Frame, beside: Sequence[Text], buyer: Sequence[Text]) -> list[Text]:
    """Finds the label of the buyer, and the known labels inside the two blocks."""
    pairs = [
        *product(beside, SELLER_LAYOUT.marks),
        *product(_cut_label(frame, buyer), BUYER_LAYOUT.marks),
    ]
    found = [line.search(mark.pattern) for line, mark in pairs]
    return [_get_buyer_label(frame, buyer[0]), *filter(None, found)]


def read_seller(document: Document, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads the block at the left edge, beside the numbers of the document."""
    frame, title = heading
    starts = [line.cells[0] for line in lines]
    end = SELLER_END + 1
    block = [start for start in starts if frame.is_text(start, USUAL, LEFT, end)]
    if block and frame.is_below(title, block[0], TITLE_TO_SELLER):
        _read_block(document, frame, block, SELLER_LAYOUT)


def read_buyer(document: Document, frame: Frame, lines: Sequence[Text], language: Language) -> None:
    """Reads the label and the block beside it, which may go on at the top of the next page."""
    label = _get_buyer_label(frame, lines[0])
    is_label = frame.is_text(label, USUAL, LEFT, LABEL_END)
    if not is_label or not language.claim(document, label, BUYER):
        return
    parts = _cut_label(frame, lines)
    filled = filter(None, parts)
    block = [part for part in filled if frame.is_text(part, USUAL, BUYER_START)]
    # Without the first line, nobody knows where the block starts.
    if block and block[0] is parts[0]:
        _read_block(document, frame, block, BUYER_LAYOUT)


def _get_buyer_label(frame: Frame, line: Text) -> Text:
    """Returns the label at the start of the first line of the buyer."""
    return line.within(right=frame.place(LABEL_END))


def _cut_label(frame: Frame, lines: Sequence[Text]) -> list[Text]:
    """Returns the lines of the buyer without the label beside the first one."""
    first, *others = lines
    return [first.within(left=frame.place(LABEL_END)), *others]


def _read_block(document: Document, frame: Frame, lines: Sequence[Text], layout: Layout) -> None:
    """Reads a block, if every line of it is certain."""
    are_near = [frame.follows(*pair, LINE) for pair in pairwise(lines)]
    if not all(are_near):
        return
    for part in _split_block(frame, lines, layout):
        if part.mark:
            document.label(part.label, part.mark.label)
        document.data.read(part.name, *part.lines)


def _split_block(frame: Frame, lines: Sequence[Text], layout: Layout) -> list[Part]:
    """Puts the lines of each field together, or returns nothing if one line is not certain."""
    parts = [Part(layout.name, [])]
    before = lines[0]
    for line in lines:
        part = _find_mark(line, layout)
        if part:
            parts.append(part)
        elif _continues(frame, parts[-1], before, line, layout.width):
            parts[-1].lines.append(line)
        else:
            return []
        before = line
    return parts if _are_certain(parts[1:], layout) else []


def _continues(frame: Frame, part: Part, before: Text, line: Text, width: float) -> bool:
    """Tells whether a line belongs to the field above it, which needs no reason only for the name and the address."""
    if part.mark is None:
        return not has_label(line)
    return frame.is_wrapped(before, line, width)


def _find_mark(line: Text, layout: Layout) -> Part | None:
    """Finds the label with which a line starts."""
    for mark in layout.marks:
        label = line.search(mark.pattern)
        if label:
            rest = line.within(left=label.right)
            return Part(mark.name, [rest] if rest else [], mark, label)
    return None


def _are_certain(parts: Sequence[Part], layout: Layout) -> bool:
    """Tells whether the fields with a label are in their order, and each has a text that can be its value."""
    places = [layout.marks.index(part.mark) for part in parts if part.mark]
    is_ordered = places == sorted(set(places))
    are_values = [part.has_value for part in parts]
    if len(parts) > 1:
        # An address can have the word "VAT" too, but nothing of it is below the e-mail address.
        are_values[-1] = bool(parts[-1].lines)
    return is_ordered and all(are_values)
