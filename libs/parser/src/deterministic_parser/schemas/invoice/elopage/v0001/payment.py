"""Reads the last page, which has the details of the payment: two lists with a label beside each value."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.bank import read_bank
from deterministic_parser.schemas.invoice.elopage.v0001.dates import CLOCK, parse_date, parse_time, parse_update_date
from deterministic_parser.schemas.invoice.elopage.v0001.frame import LARGE, RIGHT, TOLERANCE, USUAL, Block, Zone
from deterministic_parser.schemas.invoice.elopage.v0001.reader import runs_into_label, split_known
from deterministic_parser.schemas.invoice.elopage.v0001.repeated import Repeated
from deterministic_parser.schemas.invoice.elopage.v0001.rows import find_beside

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader

    # The numbers of the first page, by the names of their fields.
    Printed = Mapping[str, str]
    # A label and the text beside it.
    Row = tuple[Text, Block | None]

HEADING = Zone((-5, 250), LARGE, (0, None))
UPDATED = Zone((250, 510), LARGE, (None, RIGHT))
LEFT_LABELS = Zone((-5, 120), USUAL, (0.6, None))
LEFT_TEXTS = Zone((120, 272), USUAL, (125.5, None))
LEFT_WIDTH = 125
RIGHT_SPAN = (375, 540)
RIGHT_LABELS = Zone((272, 375), USUAL, (None, 374.5))
RIGHT_TEXTS = Zone(RIGHT_SPAN, USUAL, (None, RIGHT))
RIGHT_WIDTH = 123.5
# A text without spaces that is too long starts here and reaches into the right margin.
LONG_TEXT = 376.1
RECEIVED = "payment_received_on"
TRANSACTION = "transaction_id"
LEFT_FIELDS: Mapping[str, Label] = MappingProxyType(
    {RECEIVED: labels.RECEIVED, TRANSACTION: labels.TRANSACTION, "payment_method": labels.METHOD},
)


def is_payment_page(frame: Frame, lines: Sequence[Text]) -> bool:
    """Tells whether a page starts with the heading of the payment details."""
    return bool(frame.take(lines[:1], HEADING))


def read_payment(reader: Reader, lines: Sequence[Text], printed: Printed, total: Money) -> None:
    """Reads the page. Some of it repeats `printed` and `total`, which are what the first page says."""
    first, *others = lines
    heading = reader.frame.take([first], HEADING)[0]
    if not reader.claim(heading, labels.PAYMENT):
        return
    for updated in reader.frame.take([first], UPDATED):
        _read_update(reader, updated)
    _read_left(reader, others)
    _read_right(reader, others, Repeated(printed, total, set()))


def _read_update(reader: Reader, text: Text) -> None:
    entry = split_known(text, labels.UPDATED)
    clock = entry.rest.search(CLOCK) if entry else None
    if entry is None or clock is None:
        return
    reader.document.label(entry.label, labels.UPDATED)
    day = entry.rest.within(right=clock.left)
    reader.document.data.read("payment_updated_on", day, convert=parse_update_date)
    reader.document.data.read("payment_updated_at", clock, convert=parse_time)


def _read_left(reader: Reader, lines: Sequence[Text]) -> None:
    frame = reader.frame
    blocks = _keep_whole(frame, frame.find_blocks(lines, LEFT_TEXTS), LEFT_WIDTH)
    rows = _put_beside(frame, frame.take(lines, LEFT_LABELS), blocks)
    waiting = dict(LEFT_FIELDS)
    for place, (label, block) in enumerate(rows):
        if labels.BANK.is_known(label.text):
            read_bank(reader, label, blocks)
            continue
        known = _find_left_field(label)
        name = known or _guess_left_field(reader, rows[place:], place)
        field = waiting.pop(name, None) if name else None
        if name and field and reader.claim(label, field) and block:
            _read_left_field(reader, name, block)


def _read_left_field(reader: Reader, name: str, block: Block) -> None:
    if name == RECEIVED:
        reader.document.data.read(name, *block.lines, convert=parse_date)
    else:
        reader.document.data.read(name, *block.lines)


def _find_left_field(label: Text) -> str | None:
    for name, known in LEFT_FIELDS.items():
        if known.is_known(label.text):
            return name
    return None


def _guess_left_field(reader: Reader, rows: Sequence[Row], place: int) -> str | None:
    """Finds the field of a label in another language, if its place and its text say for certain which one it is.

    The first row has the date of the payment. Only the transaction ID can stand between it and the payment method.
    """
    (_, block), *below = rows
    if not reader.is_foreign or block is None:
        return None
    if place == 0:
        return RECEIVED if parse_date(block.text) else None
    if place > 1 or not below or not block.text.isdecimal():
        return None
    next_label, _ = below[0]
    return TRANSACTION if labels.METHOD.is_known(next_label.text) else None


def _read_right(reader: Reader, lines: Sequence[Text], repeated: Repeated) -> None:
    frame = reader.frame
    found = frame.find_blocks(lines, RIGHT_TEXTS)
    found.extend(_find_long_texts(frame, lines))
    blocks = _keep_whole(frame, found, RIGHT_WIDTH)
    for label, block in _put_beside(frame, frame.take(lines, RIGHT_LABELS), blocks):
        repeated.read(reader, label, block)


def _keep_whole(frame: Frame, blocks: Iterable[Block], width: float) -> list[Block]:
    whole = [block for block in blocks if frame.is_wrapped(block, width)]
    return [block for block in whole if not runs_into_label(block, *labels.PAYMENT_LABELS)]


def _put_beside(frame: Frame, names: Iterable[Text], blocks: Sequence[Block]) -> list[Row]:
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
