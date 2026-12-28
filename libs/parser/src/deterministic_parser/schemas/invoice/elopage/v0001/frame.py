"""Knows the places of the layout, and what belongs together there."""

from dataclasses import dataclass
from itertools import pairwise
from math import isclose
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.spacing import drop_crowded, measure_distance

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.elopage.v0001.check import Header

# All lengths are in points of a page that is printed at its full size, and places are counted from the left edge of its
# content.
HEADER_SIZE = 6.6
DESCRIPTION_HEADER = 56.5
RIGHT = 499.4
# The font sizes.
HUGE = 12.0
LARGE = 8.4
USUAL = 7.2
SMALL = 6.0
TINY = 5.4
# The makers of the PDFs measure text a little differently.
TOLERANCE = 1.3
SAME_SIZE = 0.04
# The height of a line, in units of the font size. It is larger if a text beside it stands a little higher or lower.
HIGHEST_LINE = 1.02
# From the top of one line of a text to the top of the next, in units of the font size.
NEAREST_LINE = 0.98
FARTHEST_LINE = 1.4
# The width of a space, in units of the font size.
SPACE = 0.28


class Zone(NamedTuple):
    """A part of the page's width, the font size of its text, and the edge at which that is aligned."""

    span: tuple[float, float]
    size: float
    # A text starts at the first one or ends at the second one.
    edges: tuple[float | None, float | None]


class Block(NamedTuple):
    """Lines that follow each other in one zone."""

    lines: Sequence[Text]

    @property
    def page(self) -> int:
        """The number of the page."""
        return self.lines[0].page

    @property
    def left(self) -> float:
        """The left edge of the first line."""
        return self.lines[0].left

    @property
    def top(self) -> float:
        """The top edge of the first line."""
        return self.lines[0].top

    @property
    def last_top(self) -> float:
        """The top edge of the last line."""
        return self.lines[-1].top

    @property
    def centre(self) -> float:
        """The middle between the first and the last line."""
        return (self.top + self.last_top) / 2

    @property
    def text(self) -> str:
        """The lines with their breaks."""
        return "\n".join(line.text for line in self.lines)


@dataclass(frozen=True, slots=True)
class Frame:
    """The left edge of the page's content, and the scale at which it is printed."""

    left: float
    scale: float

    def place(self, distance: float) -> float:
        """Returns the edge that is so far from the left edge of the content."""
        return self.left + distance * self.scale

    def measure_place(self, edge: float) -> float:
        """Returns how far an edge is from the left edge of the content."""
        return (edge - self.left) / self.scale

    def is_at(self, edge: float, distance: float) -> bool:
        """Tells whether an edge is at a place."""
        return abs(self.measure_place(edge) - distance) <= TOLERANCE

    def has_size(self, text: Text, size: float) -> bool:
        """Tells whether a text is printed in a font size."""
        return isclose(text.size, size * self.scale, rel_tol=SAME_SIZE)

    def is_distance(self, before: float, after: float, shortest: float, longest: float) -> bool:
        """Tells whether the distance of two edges is between two lengths."""
        distance = (after - before) / self.scale
        return shortest <= distance <= longest

    def cut(self, line: Text, zone: Zone) -> Text:
        """Returns what a line has in a zone, whatever it is."""
        left, right = map(self.place, zone.span)
        return line.within(left=left, right=right)

    def take(self, lines: Iterable[Text], zone: Zone) -> list[Text]:
        """Takes from each line the text of a zone, if it is a single one that is aligned as it must be."""
        parts = [self.cut(line, zone) for line in lines]
        return [part for part in parts if part and self._is_in(part, zone)]

    def find_blocks(self, lines: Iterable[Text], zone: Zone) -> list[Block]:
        """Finds the texts of a zone, whose lines may be wrapped."""
        parts = drop_crowded(self.take(lines, zone))
        blocks: list[list[Text]] = []
        for part in parts:
            if blocks and follows(blocks[-1][-1], part):
                blocks[-1].append(part)
            else:
                blocks.append([part])
        return list(map(Block, blocks))

    def is_wrapped(self, block: Block, width: float, *, inside_words: bool = False) -> bool:
        """Tells whether each line of a text can only be the rest of the one above, which had no space for it.

        So a line that somebody has added below a text is not taken for a part of it.
        """
        pattern = r"^\S" if inside_words else r"^\S+"
        for before, after in pairwise(block.lines):
            word = after.search(pattern)
            needed = _measure(before) + _measure(word)
            if needed + SPACE * before.size <= width * self.scale:
                return False
        return True

    def _is_in(self, part: Text, zone: Zone) -> bool:
        if not self.has_size(part, zone.size) or not is_single(part):
            return False
        start, end = zone.edges
        if start is not None and self.is_at(part.left, start):
            return True
        return end is not None and self.is_at(part.right, end)


def make_frame(header: Header) -> Frame:
    """Measures the frame at the header of the table."""
    scale = header.description.size / HEADER_SIZE
    return Frame(header.description.left - DESCRIPTION_HEADER * scale, scale)


def is_single(line: Text) -> bool:
    """Tells whether a line is one text: it has no wide gap, and all of it stands on the same baseline."""
    height = (line.bottom - line.top) / line.size
    return len(line.cells) == 1 and height <= HIGHEST_LINE


def follows(before: Text, after: Text) -> bool:
    """Tells whether a line is as far below another one as in the same text."""
    distance = measure_distance(before, after)
    return NEAREST_LINE <= distance <= FARTHEST_LINE


def is_next(before: Block, after: Block) -> bool:
    """Tells whether a text starts right below another one, without a space between them."""
    return follows(before.lines[-1], after.lines[0])


def take_run(blocks: Sequence[Block]) -> list[Block]:
    """Takes the texts from the first one until one does not stand right below the one before it."""
    run = list(blocks[:1])
    for block in blocks[1:]:
        if not is_next(run[-1], block):
            break
        run.append(block)
    return run


def squash(text: str) -> str:
    """Leaves out all gaps, because a text may wrap at another place on another page."""
    return "".join(text.split())


def _measure(text: Text | None) -> float:
    return text.right - text.left if text else 0
