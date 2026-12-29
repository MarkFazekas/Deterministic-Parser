"""Reads the seller: its name, sometimes a handle, its address, and its numbers for the tax."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text, warn_about_labels
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE, SAME_DISTANCE, squash
from deterministic_parser.schemas.invoice.stripe.v0001.labelled_lines import (
    is_label,
    starts_with_label,
    warn_about,
)
from deterministic_parser.schemas.invoice.stripe.v0001.labels import LABELS, TAX_RATE, USUAL_IN_TEXTS

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.columns import Column
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame

    Lines = Sequence[Text]

# In units of the usual font size.
# Lines of the tax numbers can start with a space.
SPACE = 0.19
# A handle such as "@maple" has a background that is larger than its text.
TAG_INDENT = 0.57
TAG_GAPS = (0.7, 1)
TAG = r"(?<=\s)@\S+$"
# From the top of one line to the top of the next: above and below a handle, and between two blocks.
TAG_DISTANCES = (1.5, 1.67, 1.83)
BLOCK_DISTANCES = (1.7, 2.1)
# Such as "EX VAT 5": a country and the kind of the number in capitals, and a word with a digit. Without an
# address, a tax number stands where the address would be.
TAX_ID = r"^[A-Z]{2}(?: [A-Z]+)+ [^ :]*[0-9][^ :]*$"
# Such as "Tax ID: 5", with no word behind it, but not "Tax: 5".
LABELLED_TAX_ID = r"^(?!(?i:tax)\s*:)[^:]*\b(?i:tax|vat)\b[^:]*:[^:a-z]*$"
# The space on the right of a column.
SPACE_BETWEEN = 1
OTHER_LABELS = tuple(label for label in LABELS if label != TAX_RATE)
# The name, the address and the tax numbers.
BLOCK_COUNT = 3


class Seller(NamedTuple):
    """The lines of the seller."""

    name_and_address: Lines
    tax_ids: Lines
    tag: Lines = ()
    # How many lines the name has, if that is certain without the brand.
    name_length: int | None = None


def read_seller(document: Document, finder: SellerFinder, brand: str) -> None:
    """Reads the seller, if every line is at its place."""
    seller = finder.find()
    if seller is None:
        return
    lines = seller.name_and_address
    others = (*seller.tag, *seller.tax_ids)
    has_label = any(map(is_label, others))
    if has_label or not read_free_text(document, "seller", lines, clear=(), usual=USUAL_IN_TEXTS):
        return
    document.data.read("seller_handle", *seller.tag)
    document.data.read("seller_tax_ids", *seller.tax_ids)
    warn_about(document, filter(_is_tax_id, lines))
    _warn_about_tax_ids(document, seller.tax_ids)
    length = seller.name_length or _find_brand(lines, brand)
    if length:
        name = [line.text for line in lines[:length]]
        document.data.derive("seller_name", "\n".join(name))


class SellerFinder:
    """Finds the parts of the seller.

    In some documents a space is below the name, as below the label of the buyer. Nothing tells the name from the
    address in the others, except for the handle, the space at the end of its line, and the brand.
    """

    def __init__(self, frame: Frame, column: Column, *, has_name_gap: bool | None) -> None:
        """Takes the column, and whether a space is below the names in this document, if that is known."""
        self._frame = frame
        self._column = column
        self._has_name_gap = has_name_gap

    def find(self) -> Seller | None:
        """Returns the parts, or nothing if a line is not at its place."""
        first, *others = self._column.lines
        name, tag = self._split_tag(first)
        contains = self._column.contains
        tag_lines = [line for line in others if contains(self._frame, line, TAG_INDENT)]
        address = [line for line in others if line not in tag_lines]
        lines = [name, *address]
        if not self._are_at_their_places(lines):
            return None
        if tag_lines:
            return None if tag else self._find_around_tag(lines, tag_lines)
        return self._find_blocks(lines, tag)

    def _find_blocks(self, lines: Lines, tag: Lines) -> Seller | None:
        blocks = self._split_blocks(lines)
        if self._has_name_gap:
            # If there are only two blocks, the second one is taken for the address.
            return _join(blocks, tag, len(blocks[0]))
        if self._has_name_gap is None and len(blocks) > 1:
            return None
        is_clear = bool(tag) or not self._is_name_wrapped(lines)
        return _join([[], *blocks], tag, 1 if is_clear else None)

    def _find_around_tag(self, lines: Lines, tag: Lines) -> Seller | None:
        """Finds the parts if the handle has lines of its own, which end the name."""
        first_line = tag[0]
        name = [line for line in lines if line.top < first_line.top]
        rest = lines[len(name) :]
        frame = self._frame
        is_below = frame.is_block((name[-1], first_line), *TAG_DISTANCES)
        end = (tag[-1], *rest[:1])
        is_above = frame.is_block(end, *TAG_DISTANCES)
        are_blocks = frame.is_block(name, LINE) and frame.is_block(tag, LINE)
        has_sign = first_line.text.startswith("@")
        if not is_below or not is_above or not are_blocks or not has_sign:
            return None
        blocks = self._split_blocks(rest)
        return _join([name, *blocks], tag, len(name))

    def _split_blocks(self, lines: Lines) -> list[Lines]:
        """Cuts the lines where there is a space between them."""
        narrowest, _ = BLOCK_DISTANCES
        distances = [self._frame.measure(*pair) for pair in pairwise(lines)]
        gaps = enumerate(distances, start=1)
        cuts = [place for place, distance in gaps if distance > narrowest]
        edges = [0, *cuts, len(lines)]
        return [lines[start:end] for start, end in pairwise(edges)]

    def _are_at_their_places(self, lines: Lines) -> bool:
        """Tells whether every line is in the column, and as far below the one above as in the same or the next block."""
        _, widest = BLOCK_DISTANCES
        nearest = LINE - SAME_DISTANCE
        pairs = pairwise(self._column.lines)
        distances = [self._frame.measure(*pair) for pair in pairs]
        are_regular = [nearest <= distance <= widest for distance in distances]
        return all(are_regular) and all(map(self._is_inside, lines))

    def _is_inside(self, line: Text) -> bool:
        contains = self._column.contains
        return contains(self._frame, line) or contains(self._frame, line, SPACE)

    def _is_name_wrapped(self, lines: Lines) -> bool:
        """Tells whether the second line may belong to the name."""
        limit = self._column.end - self._frame.scale(SPACE_BETWEEN)
        if len(lines) == 1:
            return False
        name, below, *_ = lines
        return self._frame.is_wrapped(name, below, limit)

    def _split_tag(self, line: Text) -> tuple[Text, Lines]:
        """Splits the first line into the name and the handle, which has a wider gap before it than a word."""
        tag = line.search(TAG)
        if tag is None:
            return line, ()
        name = line.within(right=tag.left)
        narrowest, widest = TAG_GAPS
        gap = (tag.left - name.right) / self._frame.unit
        return (name, (tag,)) if narrowest <= gap <= widest else (line, ())


def _warn_about_tax_ids(document: Document, lines: Lines) -> None:
    """Warns about each line that may be something else, such as "Total excluding tax: 5"."""
    others = [line for line in lines if not _is_labelled_tax_id(line)]
    known = [line for line in others if starts_with_label(line)]
    warn_about(document, known)
    warn_about_labels(document, [line for line in others if line not in known], USUAL_IN_TEXTS)


def _is_labelled_tax_id(line: Text) -> bool:
    """Tells whether a line is like "Tax ID: 5". It may start with the label "Tax", but with no other one."""
    return line.search(LABELLED_TAX_ID) is not None and not starts_with_label(line, OTHER_LABELS)


def _is_tax_id(line: Text) -> bool:
    return line.search(TAX_ID) is not None


def _join(blocks: Sequence[Lines], tag: Lines, name_length: int | None) -> Seller | None:
    if len(blocks) > BLOCK_COUNT:
        return None
    name, address, tax_ids = (*blocks, (), ())[:BLOCK_COUNT]
    return Seller([*name, *address], tax_ids, tag, name_length)


def _find_brand(lines: Lines, brand: str) -> int | None:
    """Finds the lines that have the same name as the brand."""
    text = ""
    for count, line in enumerate(lines, start=1):
        text += squash(line.text)
        if text == brand:
            return count
    return None
