"""Finds what every page has: the number of the invoice, the corner with the number of the page, and the footer."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.postal_services.v0001.frame import (
    CORNER_RIGHT,
    HEAD,
    HEAD_LINE,
    LEFT,
    SAME_TOP,
    TABLE,
    TITLE,
    is_near,
    is_run,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.values import squash

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

TITLE_TOP = 72.5
# The top of the label of the number on the first page, and on the others.
FIRST_TOP = 99.7
OTHER_TOP = 75.7
# From that top to the end of the number below it.
FRAME_HEIGHT = 24
FOOTER_TOP = 761.7
# Nothing of the tables goes below this.
BODY_BOTTOM = 757


class Frame(NamedTuple):
    """The parts of a page. A part that is not at its place is missing."""

    page: Text
    title: Text | None
    number_label: Text | None
    number: Text | None
    mark: Text | None
    # Such as "Page 1/2".
    page_number: Text | None
    footer: Sequence[Text]
    # The lines between the top and the footer.
    lines: Sequence[Text]


def find_frames(document: Document) -> Sequence[Frame]:
    """Finds the parts of each page."""
    return [_find_frame(page, index) for index, page in enumerate(document.pages)]


def _find_frame(page: Text, index: int) -> Frame:
    top = OTHER_TOP if index else FIRST_TOP
    cells = page.within(bottom=top + FRAME_HEIGHT).cells
    title = _find_at(cells, TITLE_TOP, TITLE)
    footer = page.within(top=BODY_BOTTOM).lines
    return Frame(
        page=page,
        title=None if index else title,
        number_label=_find_at(cells, top),
        number=_find_at(cells, top + HEAD_LINE),
        mark=_find_corner(cells, top),
        page_number=_find_corner(cells, top + HEAD_LINE),
        footer=_find_footer(footer),
        lines=page.within(top=top + FRAME_HEIGHT, bottom=BODY_BOTTOM).lines,
    )


def _find_at(cells: Sequence[Text], top: float, size: float = HEAD) -> Text | None:
    in_line = _list_at(cells, top)
    found = [cell for cell in in_line if starts_at(cell, LEFT, size)]
    return found[0] if len(found) == 1 else None


def _list_at(cells: Sequence[Text], top: float) -> Sequence[Text]:
    return [cell for cell in cells if is_near(cell.top, top, SAME_TOP)]


def _find_corner(cells: Sequence[Text], top: float) -> Text | None:
    in_line = [cell for cell in _list_at(cells, top) if is_text(cell, HEAD)]
    found = [cell for cell in in_line if is_near(cell.right, CORNER_RIGHT)]
    return found[0] if len(found) == 1 else None


def _find_footer(lines: Sequence[Text]) -> Sequence[Text]:
    """Takes the lines from the usual top on, if all of them follow each other."""
    if not lines or not is_near(lines[0].top, FOOTER_TOP, SAME_TOP):
        return ()
    are_aligned = all(starts_at(line, LEFT, TABLE) for line in lines)
    return lines if are_aligned and is_run(lines, HEAD_LINE) else ()


def join_lines(lines: Sequence[Text]) -> str:
    """Joins lines without any gap, to compare them with others."""
    return squash("".join(line.text for line in lines))
