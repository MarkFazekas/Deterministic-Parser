"""Reads the seller, and the buyer below it. Their first lines have no labels."""

from itertools import pairwise
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.hotmart.v0001.codes import is_code, is_country_and_number, is_email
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
    LABELLED_LINE,
    SELLER_VAT,
    has_label,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.hotmart.v0001.frame import Distance, Frame, Heading

TITLE_TO_SELLER: Distance = (53.2, 57.2)
# Between the label of the buyer and the first line.
LABEL_END = 62


class Block(NamedTuple):
    """What tells one of the two blocks from the other. The labels are in the order in which they are printed."""

    name: str
    labels: tuple[Label, ...]
    width: float


class Part(NamedTuple):
    """The lines of a field. The name and the address have no label."""

    lines: list[Text]
    label: Label | None = None
    wording: Text | None = None


SELLER_BLOCK = Block("seller", (SELLER_VAT,), SELLER_END - LEFT)
BUYER_BLOCK = Block("buyer", (EMAIL, BUYER_VAT), CONTENT_END - BUYER_START - 1)
FIELDS: Mapping[Label, str] = MappingProxyType(
    {SELLER_VAT: "seller_vat_number", EMAIL: "buyer_email", BUYER_VAT: "buyer_vat_number"}
)
# The word can also be in a name, so only the number behind it tells what it is.
VAT_START = r"^VAT(?=\s|$)"


def find_buyer(frame: Frame, lines: Sequence[Text]) -> int | None:
    """Returns the place of the line with the label of the buyer, the last one that starts at the left edge."""
    starts = [line for line in lines if frame.is_at(line.left, LEFT)]
    return lines.index(starts[-1]) if starts else None


def read_seller(document: Document, heading: Heading, lines: Sequence[Text]) -> None:
    """Reads the block at the left edge, beside the numbers of the document."""
    frame, title = heading
    starts = [line.cells[0] for line in lines]
    end = SELLER_END + 1
    block = [start for start in starts if frame.is_text(start, USUAL, LEFT, end)]
    if block and frame.is_below(title, block[0], TITLE_TO_SELLER):
        _read_block(document, frame, block, SELLER_BLOCK)


def read_buyer(document: Document, frame: Frame, lines: Sequence[Text]) -> None:
    """Reads the label and the block beside it, which may go on at the top of the next page."""
    label = _get_buyer_label(frame, lines[0])
    is_label = frame.is_text(label, USUAL, LEFT, LABEL_END)
    if not is_label or not document.label(label, BUYER):
        return
    parts = _cut_label(frame, lines)
    filled = filter(None, parts)
    block = [part for part in filled if frame.is_text(part, USUAL, BUYER_START)]
    # Without the first line, nobody knows where the block starts.
    if block and block[0] is parts[0]:
        _read_block(document, frame, block, BUYER_BLOCK)


def _get_buyer_label(frame: Frame, line: Text) -> Text:
    """Returns the label at the start of the first line of the buyer."""
    return line.within(right=frame.place(LABEL_END))


def _cut_label(frame: Frame, lines: Sequence[Text]) -> list[Text]:
    """Returns the lines of the buyer without the label beside the first one."""
    first, *others = lines
    return [first.within(left=frame.place(LABEL_END)), *others]


def _read_block(document: Document, frame: Frame, lines: Sequence[Text], block: Block) -> None:
    """Reads a block, if every line of it is certain."""
    are_near = [frame.follows(*pair, LINE) for pair in pairwise(lines)]
    if not all(are_near):
        return
    parts = _split_block(document, frame, lines, block)
    if not parts or not _are_certain(parts, block):
        return
    address, *labelled = parts
    _read_address(document, block.name, address.lines)
    for lines_of_field, label, wording in labelled:
        if label and document.label(wording, label):
            document.data.read(FIELDS[label], *lines_of_field)


def _read_address(document: Document, name: str, lines: Sequence[Text]) -> None:
    """Reads the name and the address. They are free text, so a line may have a label of its own."""
    document.data.read(name, *lines)
    for line in lines:
        if line.search(LABELLED_LINE):
            message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
            document.warn("labelled_line_in_text", message, line)


def _split_block(document: Document, frame: Frame, lines: Sequence[Text], block: Block) -> list[Part]:
    """Puts the lines of each field together, or returns nothing if one line is not certain."""
    parts = [Part([])]
    before = lines[0]
    for line in lines:
        part = _find_label(document, line, block)
        if part:
            parts.append(part)
        elif _continues(frame, parts[-1], (before, line), block.width):
            parts[-1].lines.append(line)
        else:
            return []
        before = line
    return parts


def _continues(frame: Frame, part: Part, pair: tuple[Text, Text], width: float) -> bool:
    """Tells whether a line belongs to the field above it, which needs no reason only for the name and the address."""
    if part.label is None:
        return not has_label(pair[1])
    return frame.is_wrapped(*pair, width)


def _find_label(document: Document, line: Text, block: Block) -> Part | None:
    """Finds the label with which a line starts, if it is certain what belongs to it."""
    if BUYER_VAT in block.labels:
        wording = line.search(VAT_START)
        if wording:
            rest = line.within(left=wording.right)
            return Part([rest] if rest else [], BUYER_VAT, wording)
    found = document.split_label(line, *block.labels)
    if found is None or found.rest is None:
        return None
    lines = [found.rest] if found.rest else []
    return Part(lines, found.label, found.wording)


def _are_certain(parts: Sequence[Part], block: Block) -> bool:
    """Tells whether the labels are in their order, and each has a value of the right form."""
    labels = [part.label for part in parts if part.label]
    places = list(map(block.labels.index, labels))
    # An address can have the word "VAT" too, but nothing of it is below the e-mail address.
    is_below_email = EMAIL in labels
    are_clear = [_is_value(part, is_below_email=is_below_email) for part in parts]
    return places == sorted(set(places)) and all(are_clear)


def _is_value(part: Part, *, is_below_email: bool) -> bool:
    if part.label is None:
        return True
    if part.label is EMAIL:
        return is_email(part.lines)
    if part.label is BUYER_VAT and not is_below_email:
        return is_country_and_number(part.lines)
    return is_code(part.lines) or is_country_and_number(part.lines)
