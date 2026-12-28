"""Finds what is below the table: the total, a small table with the sums for each VAT rate, their total, and notes."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.elopage.v0001.amounts import find_unknown_symbol, parse_money
from deterministic_parser.schemas.invoice.elopage.v0001.frame import (
    HEADER_SIZE,
    SMALL,
    USUAL,
    Block,
    Zone,
    follows,
)
from deterministic_parser.schemas.invoice.elopage.v0001.rows import match_rows
from deterministic_parser.schemas.text_flow import TextFlow

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.elopage.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.elopage.v0001.rows import Cells

    Zones = Mapping[str, Zone]

TOTAL_AMOUNT_END = 493.4
# From the label of the total to its amount.
SHORTEST_GAP = 7
LONGEST_GAP = 9
RATE = "rate"
NET = "net"
VAT = "vat"
LABEL = "label"
RATES: Zones = MappingProxyType(
    {
        RATE: Zone((330, 392), SMALL, (None, 389.4)),
        NET: Zone((392, 443.5), SMALL, (None, 441.6)),
        VAT: Zone((443.5, 510), SMALL, (None, 493)),
    }
)
SUMS: Zones = MappingProxyType(
    {
        LABEL: Zone((230, 338.5), HEADER_SIZE, (None, 336.4)),
        NET: Zone((338.5, 443.5), HEADER_SIZE, (None, 441.4)),
        VAT: Zone((443.5, 510), HEADER_SIZE, (None, 493.8)),
    }
)
# The widths in which an amount wraps.
RATE_WIDTH = 45.5
SUM_WIDTH = 97.5
NOTES = Zone((-5, 510), USUAL, (0, None))
NOTES_WIDTH = 499
# From the last line of the totals to the first note.
SHORTEST_TO_NOTES = 26
LONGEST_TO_NOTES = 32
# The space above the content of each page, and below it, where the page has its notice and its number.
MARGINS = (28, 149)


class Total(NamedTuple):
    """The line with the total."""

    label: Text
    amount: Text
    money: Money


class Totals(NamedTuple):
    """The total, the header and the rows of the small table, their sums, and the notes."""

    total: Total
    header: Cells
    rates: Sequence[Cells]
    # Empty if they are not as they must be.
    sums: Cells
    notes: Sequence[Text]


def find_totals(frame: Frame, closing: Sequence[Text]) -> Totals:
    """Finds the parts of the totals."""
    total = _find_total(frame, closing)
    rates = _find_rows(frame, closing, RATES, RATE_WIDTH)
    sums = _find_rows(frame, closing, SUMS, SUM_WIDTH)
    header: Cells = {}
    # The first row is the header, whose texts have no digits.
    if rates and all(map(_is_label, rates[0].values())):
        header, *rates = rates
    only_sums: Cells = sums[0] if len(sums) == 1 else {}
    notes = _find_notes(frame, closing, only_sums) if only_sums else ()
    return Totals(total, header, rates, only_sums, notes)


def _find_total(frame: Frame, closing: Sequence[Text]) -> Total:
    """Finds the total in the first line below the table: an amount with its label close to it."""
    for line in closing[:1]:
        label, *amounts = line.cells
        for amount in amounts[:1]:
            money = parse_money(amount.text)
            if money and len(amounts) == 1 and _is_total(frame, label, amount):
                return Total(label, amount, money)
            _refuse_unknown_currency(amount)
    message = "The total is not below the table"
    raise SchemaError(message)


def _refuse_unknown_currency(amount: Text) -> None:
    """Says why an amount is not understood, if only its currency is not."""
    symbol = find_unknown_symbol(amount.text)
    if symbol:
        message = f'"{symbol}" at the total is not a currency that the schema knows'
        raise SchemaError(message)


def _is_total(frame: Frame, label: Text, amount: Text) -> bool:
    if not frame.has_size(label, USUAL):
        return False
    if not frame.is_distance(label.right, amount.left, SHORTEST_GAP, LONGEST_GAP):
        return False
    return frame.has_size(amount, USUAL) and frame.is_at(amount.right, TOTAL_AMOUNT_END)


def _find_rows(frame: Frame, lines: Iterable[Text], zones: Zones, width: float) -> list[Cells]:
    """Finds the rows of a table with one font size."""
    columns: dict[str, list[Block]] = {}
    for name, zone in zones.items():
        same_size = [line for line in lines if frame.has_size(line, zone.size)]
        blocks = frame.find_blocks(same_size, zone)
        columns[name] = [block for block in blocks if _is_whole(frame, block, width)]
    return match_rows(frame, next(iter(zones)), columns)


def _is_whole(frame: Frame, block: Block, width: float) -> bool:
    """Tells whether the lines of a text belong together. An amount wraps where there is no space, also in a number."""
    return _is_label(block) or frame.is_wrapped(block, width, inside_words=True)


def _is_label(block: Block) -> bool:
    return all(line.search("[0-9]") is None for line in block.lines)


def _find_notes(frame: Frame, closing: Iterable[Text], sums: Cells) -> list[Text]:
    """Finds the notes, which start with stars. Any other line must be the rest of the one above it."""
    end = max(cell.last_top for cell in sums.values())
    place = (sums[LABEL].page, end)
    below = [line for line in closing if (line.page, line.top) > place]
    notes: list[Text] = []
    for line in frame.take(below, NOTES):
        if notes:
            is_near = follows(notes[-1], line)
            pair = Block((notes[-1], line))
            is_rest = frame.is_wrapped(pair, NOTES_WIDTH)
        else:
            is_near = _is_below_sums(frame, place, line)
            is_rest = False
        if not is_near or not (is_rest or line.text.startswith("*")):
            break
        notes.append(line)
    last_sum = sums[LABEL].lines[-1]
    return notes if _can_start(frame, last_sum, notes) else []


def _can_start(frame: Frame, above: Text, notes: Sequence[Text]) -> bool:
    """Tells whether the notes start on the page of the sums, or on the next one because that page is full."""
    if not notes:
        return True
    top, bottom = MARGINS
    scale = frame.scale
    margins = (top * scale, bottom * scale)
    flow = TextFlow.between((above, *notes), margins)
    return flow.can_start(above, notes, LONGEST_TO_NOTES * scale)


def _is_below_sums(frame: Frame, place: tuple[int, float], line: Text) -> bool:
    """Tells whether a line is where the notes start: a little below the sums, or on the next page."""
    page, end = place
    if line.page != page:
        return line.page == page + 1
    return frame.is_distance(end, line.top, SHORTEST_TO_NOTES, LONGEST_TO_NOTES)
