"""Finds the table: rows with a number, a description, a quantity, two prices, a VAT rate and an amount."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.elopage.v0001.check import find_header
from deterministic_parser.schemas.invoice.elopage.v0001.frame import HEADER_SIZE, SMALL, Block, Zone
from deterministic_parser.schemas.invoice.elopage.v0001.rows import match_rows

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.elopage.v0001.footer import Page
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.elopage.v0001.rows import Cells

POSITION = "position"
DESCRIPTION = "description"
QUANTITY = "quantity"
NET_PRICE = "net_unit_price"
VAT_RATE = "vat_rate"
GROSS_PRICE = "gross_unit_price"
AMOUNT = "gross_amount"
HEADERS: Mapping[str, Zone] = MappingProxyType(
    {
        DESCRIPTION: Zone((50, 250), HEADER_SIZE, (56.5, None)),
        QUANTITY: Zone((250, 295.5), HEADER_SIZE, (None, 293.6)),
        NET_PRICE: Zone((295.5, 345.5), HEADER_SIZE, (None, 343.5)),
        VAT_RATE: Zone((345.5, 395.5), HEADER_SIZE, (None, 393.2)),
        GROSS_PRICE: Zone((395.5, 445.5), HEADER_SIZE, (None, 443.2)),
        AMOUNT: Zone((445.5, 510), HEADER_SIZE, (None, 492.8)),
    }
)
CELLS: Mapping[str, Zone] = MappingProxyType(
    {
        DESCRIPTION: Zone((50, 250.7), SMALL, (57.2, None)),
        QUANTITY: Zone((250.7, 295.5), SMALL, (None, 293.4)),
        NET_PRICE: Zone((295.5, 345.5), SMALL, (None, 343.1)),
        VAT_RATE: Zone((345.5, 395.5), SMALL, (None, 393.3)),
        GROSS_PRICE: Zone((395.5, 445.5), SMALL, (None, 443)),
        AMOUNT: Zone((445.5, 510), SMALL, (None, 492.6)),
    }
)
DETAILS = Zone((50, 510), SMALL, (63.2, None))
# The number stands in the middle of its column.
POSITION_COLUMN = Zone((-5, 50), SMALL, (None, None))
POSITION_CENTRE = 25.4
# How far the top of the number is from the middle of the numbers beside it.
HIGHEST_POSITION = -4.5
LOWEST_POSITION = 7
# The widths in which a text wraps.
DESCRIPTION_WIDTH = 193.5
DETAILS_WIDTH = 429.5
NUMBER_WIDTH = 42.5
# From the last line of a row to the line that describes it.
SHORTEST_TO_DETAILS = 10.5
LONGEST_TO_DETAILS = 12.5
# The largest distance of the lines of a header from its middle.
HEADER_HEIGHT = 5
# Text that is larger than the headers is below the table.
LARGER = 1.05


class Row(NamedTuple):
    """The cells of a row, its number if it has one, and the text that describes it."""

    cells: Cells
    position: Text | None
    details: Block | None


class Table(NamedTuple):
    """The table with its header on each page, and the lines below it."""

    headers: Sequence[Mapping[str, Text]]
    rows: Sequence[Row]
    closing: Sequence[Text]


def find_table(frame: Frame, pages: Iterable[Page]) -> Table:
    """Finds the parts of the table on all pages."""
    headers: list[Mapping[str, Text]] = []
    rows: list[Row] = []
    closing: list[Text] = []
    for page in pages:
        header = find_header(page.text)
        if closing or header is None:
            closing.extend(page.lines)
            continue
        headers.append(_find_header_cells(frame, page, header.line))
        start = header.line.top + HEADER_HEIGHT * frame.scale
        below = [line for line in page.lines if line.top > start]
        end = _find_end(frame, below)
        rows.extend(_find_rows(frame, below[:end]))
        closing.extend(below[end:])
    return Table(headers, rows, closing)


def _find_header_cells(frame: Frame, page: Page, middle: Text) -> dict[str, Text]:
    """Finds the headers, which may have a line above and below the middle."""
    height = HEADER_HEIGHT * frame.scale
    top = middle.top - height
    region = page.text.within(top=top, bottom=middle.bottom + height)
    near = region.lines
    cells = {POSITION: frame.cut(middle, POSITION_COLUMN)}
    for name, zone in HEADERS.items():
        blocks = frame.find_blocks(near, zone)
        if len(blocks) == 1:
            cells[name] = page.text.pick(blocks[0].lines)
    return cells


def _find_end(frame: Frame, lines: Sequence[Text]) -> int:
    largest = HEADER_SIZE * LARGER * frame.scale
    for place, line in enumerate(lines):
        if line.size > largest:
            return place
    return len(lines)


def _find_rows(frame: Frame, lines: Sequence[Text]) -> list[Row]:
    details = frame.find_blocks(lines, DETAILS)
    described = {line.top for block in details for line in block.lines}
    others = [line for line in lines if line.top not in described]
    columns = {name: _find_cells(frame, others, name) for name in CELLS}
    positions = _find_positions(frame, others)
    return [
        Row(cells, _find_position(frame, cells, positions), _find_details(frame, cells, details))
        for cells in match_rows(frame, DESCRIPTION, columns)
    ]


def _find_cells(frame: Frame, lines: Iterable[Text], name: str) -> list[Block]:
    is_number = name != DESCRIPTION
    width = NUMBER_WIDTH if is_number else DESCRIPTION_WIDTH
    blocks = frame.find_blocks(lines, CELLS[name])
    return [block for block in blocks if frame.is_wrapped(block, width, inside_words=is_number)]


def _find_positions(frame: Frame, lines: Iterable[Text]) -> list[Text]:
    parts = [frame.cut(line, POSITION_COLUMN) for line in lines]
    found = []
    for part in filter(None, parts):
        centre = (part.left + part.right) / 2
        is_number = part.text.isdecimal() and frame.has_size(part, SMALL)
        if is_number and frame.is_at(centre, POSITION_CENTRE):
            found.append(part)
    return found


def _find_position(frame: Frame, cells: Cells, positions: Iterable[Text]) -> Text | None:
    centre = cells[QUANTITY].centre
    beside = [text for text in positions if _is_position_of(frame, centre, text)]
    return beside[0] if len(beside) == 1 else None


def _is_position_of(frame: Frame, centre: float, text: Text) -> bool:
    return frame.is_distance(centre, text.top, HIGHEST_POSITION, LOWEST_POSITION)


def _find_details(frame: Frame, cells: Cells, details: Iterable[Block]) -> Block | None:
    bottom = max(cell.last_top for cell in cells.values())
    for block in details:
        is_below = frame.is_distance(bottom, block.top, SHORTEST_TO_DETAILS, LONGEST_TO_DETAILS)
        if is_below and frame.is_wrapped(block, DETAILS_WIDTH):
            return block
    return None
