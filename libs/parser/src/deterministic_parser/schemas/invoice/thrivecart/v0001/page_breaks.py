"""Tells whether a part was moved to the top of the next page, because it had no space below the text above it."""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame, Lines


class Part(NamedTuple):
    """The places of a part that the layout never breaks, in points at the usual scale.

    They were measured on PDFs of our generator, because all originals have one page.
    """

    # From the top of the paper to the first line, if the part starts a page.
    first: float
    # From the lowest last line that still had space on a page to the end of the paper.
    last: float


def is_moved(frame: Frame, before: Text, lines: Lines, distance: float, part: Part) -> bool:
    """Tells whether the lines of a part start the next page.

    This is stricter than `TextFlow`, because a whole part stands at one place only and leaves no line behind. The
    distance is the one between the part and the line before it if both are on the same page.
    """
    first = lines[0]
    is_next_page = first.page == before.page + 1
    place = part.first * frame.unit
    if not is_next_page or not frame.is_near(first.top, place):
        return False
    height = frame.measure(first, lines[-1])
    # Where the last line would be if the part had stayed on the page before.
    last = before.top + (distance + height) * frame.unit
    lowest = before.page_height - part.last * frame.unit
    return last > lowest and not frame.is_near(last, lowest)
