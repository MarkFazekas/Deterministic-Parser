"""Takes the lines that are one text, which follow each other at the same distance."""

from itertools import pairwise
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame

# From the top of a line to the top of the next one, and by how much it varies, in units of the usual font size.
Distance = tuple[float, float]

WRAPPED = (1.32, 0.14)
# A text that somebody typed may have a few empty lines.
MOST_LINES = 5
# A page is only continued on the next one if its text comes this near to the end of the paper, and the text there
# starts near its top.
FULL_PAGE = 67
PAGE_TOP = 8


def is_at(distance: float, wanted: Distance) -> bool:
    """Tells whether a distance is the wanted one."""
    usual, tolerance = wanted
    return abs(distance - usual) <= tolerance


def take_block(
    frame: Frame,
    above: Text,
    lines: Sequence[Text],
    distances: tuple[Distance, Distance],
    most_lines: int = 1,
) -> list[Text]:
    """Takes the text below a line. The distances are those to its first line, and from there to each next one."""
    first, following = distances
    if lines and is_at(frame.measure(above, lines[0]), first):
        return take_run(frame, lines, following, most_lines)
    return []


def take_run(
    frame: Frame,
    lines: Sequence[Text],
    distance: Distance,
    most_lines: int = 1,
) -> list[Text]:
    """Takes the lines from the first one until one that is not where the next line must be.

    A text can go on at the top of the next page, but only if its page is full.
    """
    run = list(lines[:1])
    for before, after in pairwise(lines):
        is_near = is_multiple(frame.measure(before, after), distance, most_lines)
        if not is_near and not _is_continued(frame, before, after):
            break
        run.append(after)
    return run


def is_multiple(distance: float, line: Distance, most_lines: int) -> bool:
    """Tells whether a distance is that of a few lines, as if some of them were empty."""
    usual, tolerance = line
    distances = [count * usual for count in range(1, most_lines + 1)]
    return any(is_at(distance, (each, tolerance)) for each in distances)


def is_at_the_top(frame: Frame, line: Text) -> bool:
    """Tells whether a line is at the top of its page."""
    return line.top <= PAGE_TOP * frame.unit


def is_at_a_break(frame: Frame, before: Text, after: Text) -> bool:
    """Tells whether a line is on the page after that of another one, which is at the end of its page."""
    is_full = before.bottom >= FULL_PAGE * frame.unit
    return is_full and after.page == before.page + 1


def _is_continued(frame: Frame, before: Text, after: Text) -> bool:
    return is_at_the_top(frame, after) and is_at_a_break(frame, before, after)
