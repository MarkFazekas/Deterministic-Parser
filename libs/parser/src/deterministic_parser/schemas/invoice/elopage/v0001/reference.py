"""Reads what is between the title and the table: the numbers of the invoice and the customer, and the date."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.cancelled import read_cancelled
from deterministic_parser.schemas.invoice.elopage.v0001.customer import read_customer
from deterministic_parser.schemas.invoice.elopage.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.elopage.v0001.frame import (
    RIGHT,
    USUAL,
    Block,
    Zone,
    follows,
    take_run,
)
from deterministic_parser.schemas.invoice.elopage.v0001.reader import Field, is_value, read_entry, split_known

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.elopage.v0001.top import Top

    # The texts of the fields by their names.
    Printed = Mapping[str, str]

NUMBER = "invoice_number"
DAY = "issue_date"
LINE = Zone((-5, 510), USUAL, (0, None))
DATE = Zone((250, 510), USUAL, (None, RIGHT))
# After the label of an empty date is a space.
EMPTY_DATE = Zone((250, 510), USUAL, (None, 497.6))
WIDTH = 378.5
# From the title to the first line.
SHORTEST_TO_NUMBERS = 26
LONGEST_TO_NUMBERS = 30


def read_numbers(reader: Reader, top: Top, confirmed: Printed) -> dict[str, str]:
    """Reads the lines, and returns the numbers as they are printed.

    `confirmed` has what stands at known labels of the payment page.
    """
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
    if not lines or lines[0].top != number.top:
        return printed
    blocks = _group(reader, lines)
    read_entry(reader, blocks[0], Field(NUMBER, labels.INVOICE_NUMBER), printed)
    rest = take_run(blocks)[1:]
    if labels.CANCELLATION.is_known(top.title.text):
        rest = read_cancelled(reader, blocks)
    read_customer(reader, rest, printed, confirmed)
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
    if not is_value(line):
        return False
    pair = Block((before, line))
    return follows(before, line) and reader.frame.is_wrapped(pair, WIDTH)
