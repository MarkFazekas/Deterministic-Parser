"""Reads what is between the title and the table: the numbers of the invoice and the customer, and the date."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.elopage.v0001.frame import RIGHT, USUAL, Block, Zone, follows, is_next
from deterministic_parser.schemas.invoice.elopage.v0001.reader import has_label, runs_into_label, split_known

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.elopage.v0001.top import Top

NUMBER = "invoice_number"
DAY = "issue_date"
CUSTOMER_ID = "customer_id"
CUSTOMER_EMAIL = "customer_email"
LINE = Zone((-5, 510), USUAL, (0, None))
DATE = Zone((250, 510), USUAL, (None, RIGHT))
# After the label of an empty date is a space.
EMPTY_DATE = Zone((250, 510), USUAL, (None, 497.6))
WIDTH = 378.5
# From the title to the first line.
SHORTEST_TO_NUMBERS = 26
LONGEST_TO_NUMBERS = 30
# Below the line about the cancelled invoice is an empty line.
SHORTEST_TO_CUSTOMER = 16
LONGEST_TO_CUSTOMER = 18
CUSTOMER_FIELDS: Mapping[str, Label] = MappingProxyType(
    {CUSTOMER_ID: labels.CUSTOMER_ID, CUSTOMER_EMAIL: labels.CUSTOMER_EMAIL},
)
NUMBER_LABELS = (labels.INVOICE_NUMBER, labels.INVOICE_DATE, *CUSTOMER_FIELDS.values())
# The date at the end of the line about the cancelled invoice.
CANCELLED_DATE = r"(?<=\s)[0-9]{1,2}\. ?\S+ ?[0-9]{4}$"
LAST_WORD = r"(?<=\s)\S+$"


def read_numbers(reader: Reader, top: Top) -> dict[str, str]:
    """Reads the lines, and returns the numbers as they are printed."""
    printed: dict[str, str] = {}
    if top.title is None or not top.below:
        return printed
    first, *others = top.below
    if not reader.frame.is_distance(top.title.top, first.top, SHORTEST_TO_NUMBERS, LONGEST_TO_NUMBERS):
        return printed
    number, *dates = first.cells
    if len(dates) == 1:
        _read_date(reader, dates[0], printed)
    lines = reader.frame.take((number, *others), LINE)
    if lines and lines[0].top == number.top:
        blocks = _group(reader, lines)
        is_cancellation = labels.CANCELLATION.is_known(top.title.text)
        _read_blocks(reader, blocks, printed, is_cancellation=is_cancellation)
    return printed


def _read_date(reader: Reader, cell: Text, printed: dict[str, str]) -> None:
    entry = split_known(cell, labels.INVOICE_DATE) or reader.split(cell)
    if entry is None:
        return
    zone = DATE if entry.rest else EMPTY_DATE
    is_in_place = bool(reader.frame.take([cell], zone))
    if is_in_place and reader.claim(entry.label, labels.INVOICE_DATE):
        reader.document.data.read(DAY, entry.rest, convert=parse_date)
        printed[DAY] = entry.rest.text


def _group(reader: Reader, lines: Sequence[Text]) -> list[Block]:
    """Puts each line together with those that continue it."""
    groups: list[list[Text]] = []
    before: Text | None = None
    for line in lines:
        if before and _continues(reader, before, line):
            groups[-1].append(line)
        else:
            groups.append([line])
        before = line
    return list(map(Block, groups))


def _continues(reader: Reader, before: Text, line: Text) -> bool:
    if has_label(line, *NUMBER_LABELS, labels.CANCELLED_NUMBER):
        return False
    pair = Block((before, line))
    if runs_into_label(pair):
        return False
    return follows(before, line) and reader.frame.is_wrapped(pair, WIDTH)


def _read_blocks(
    reader: Reader,
    blocks: Sequence[Block],
    printed: dict[str, str],
    *,
    is_cancellation: bool,
) -> None:
    """Reads the texts below each other. Only a cancellation names the invoice that it cancels."""
    number, *others = blocks
    _read_entry(reader, number, NUMBER, printed)
    if not others or not is_next(number, others[0]):
        return
    if is_cancellation and _read_cancelled(reader, others[0]):
        cancelled, *others = others
        if not others or not _is_after_space(reader, cancelled, others[0]):
            return
    _read_customer(reader, others, printed)


def _is_after_space(reader: Reader, before: Block, after: Block) -> bool:
    return reader.frame.is_distance(before.last_top, after.top, SHORTEST_TO_CUSTOMER, LONGEST_TO_CUSTOMER)


def _read_customer(reader: Reader, blocks: Sequence[Block], printed: dict[str, str]) -> None:
    before: Block | None = None
    for block in blocks:
        name = _find_customer_field(reader, block)
        is_near = before is None or is_next(before, block)
        if name is None or name in printed or not is_near:
            break
        _read_entry(reader, block, name, printed)
        before = block


def _read_entry(reader: Reader, block: Block, name: str, printed: dict[str, str]) -> None:
    label = CUSTOMER_FIELDS.get(name, labels.INVOICE_NUMBER)
    first, *others = block.lines
    entry = split_known(first, label) or reader.split(first)
    if entry is None or has_label(entry.rest, *NUMBER_LABELS):
        return
    if reader.claim(entry.label, label):
        reader.document.data.read(name, entry.rest, *others)
        rest = [line.text for line in others]
        printed[name] = "\n".join((entry.rest.text, *rest))


def _find_customer_field(reader: Reader, block: Block) -> str | None:
    """Tells which field a line is. In another language, only an email address has an "@", and an ID only digits."""
    first = block.lines[0]
    for name, label in CUSTOMER_FIELDS.items():
        if split_known(first, label):
            return name
    entry = reader.split(first)
    printed = entry.rest.text if entry else ""
    if printed.isdecimal():
        return CUSTOMER_ID
    return CUSTOMER_EMAIL if "@" in printed else None


def _read_cancelled(reader: Reader, block: Block) -> bool:
    """Reads the line about the invoice that is cancelled: its number and its date."""
    line, *others = block.lines
    entry = split_known(line, labels.CANCELLED_NUMBER)
    day = entry.rest.search(CANCELLED_DATE) if entry else None
    if entry is None or day is None or others:
        return False
    if parse_date(day.text) is None:
        return False
    before = entry.rest.within(right=day.left)
    word = before.search(LAST_WORD)
    if word is None or not reader.document.label(word, labels.CANCELLED_DATE):
        return False
    reader.document.label(entry.label, labels.CANCELLED_NUMBER)
    reader.document.data.read("cancelled_invoice_number", before.within(right=word.left))
    reader.document.data.read("cancelled_invoice_date", day, convert=parse_date)
    return True
