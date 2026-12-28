"""Finds the rows of the two lists with the details of the payment."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001.frame import RIGHT, TOLERANCE, USUAL, Block, Zone
from deterministic_parser.schemas.invoice.elopage.v0001.rows import find_beside

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame

    # A label and the text beside it.
    Row = tuple[Text, Block | None]

LEFT_LABELS = Zone((-5, 120), USUAL, (0.6, None))
LEFT_TEXTS = Zone((120, 272), USUAL, (125.5, None))
LEFT_WIDTH = 125
RIGHT_SPAN = (375, 540)
RIGHT_LABELS = Zone((272, 375), USUAL, (None, 374.5))
RIGHT_TEXTS = Zone(RIGHT_SPAN, USUAL, (None, RIGHT))
RIGHT_WIDTH = 123.5
# A text without spaces that is too long starts here and reaches into the right margin.
LONG_TEXT = 376.1


def find_left_texts(frame: Frame, lines: Iterable[Text]) -> list[Block]:
    """Finds the texts beside the labels of the first list."""
    return _keep_whole(frame, frame.find_blocks(lines, LEFT_TEXTS), LEFT_WIDTH)


def find_right_rows(frame: Frame, lines: Sequence[Text]) -> list[Row]:
    """Finds the rows of the second list."""
    found = frame.find_blocks(lines, RIGHT_TEXTS)
    found.extend(_find_long_texts(frame, lines))
    blocks = _keep_whole(frame, found, RIGHT_WIDTH)
    return put_beside(frame, frame.take(lines, RIGHT_LABELS), blocks)


def _keep_whole(frame: Frame, blocks: Iterable[Block], width: float) -> list[Block]:
    return [block for block in blocks if frame.is_wrapped(block, width)]


def put_beside(frame: Frame, names: Iterable[Text], blocks: Sequence[Block]) -> list[Row]:
    """Puts the labels together with the texts beside them, whose lines are centred."""
    rows = []
    for name in names:
        block = find_beside(frame, Block((name,)), blocks)
        rows.append((name, block))
    return rows


def _find_long_texts(frame: Frame, lines: Iterable[Text]) -> list[Block]:
    """Finds the texts that reach into the margin. All lines of one end at the same edge, the last one too."""
    starts = frame.take(lines, Zone(RIGHT_SPAN, USUAL, (LONG_TEXT, None)))
    ends = {round(frame.measure_place(line.right)) for line in starts}
    found: list[Block] = []
    for end in sorted(ends):
        if end > RIGHT + TOLERANCE:
            zone = Zone(RIGHT_SPAN, USUAL, (None, end))
            found.extend(frame.find_blocks(lines, zone))
    return [block for block in found if frame.is_at(block.left, LONG_TEXT)]
