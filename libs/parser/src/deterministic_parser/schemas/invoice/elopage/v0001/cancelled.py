"""Reads the line about the invoice that is cancelled, which only a cancellation has."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.elopage.v0001.frame import take_run
from deterministic_parser.schemas.invoice.elopage.v0001.reader import has_label, is_value, split_known

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader

# Below the line about the cancelled invoice is an empty line.
SHORTEST_TO_CUSTOMER = 16
LONGEST_TO_CUSTOMER = 18
# The date at the end of the line about the cancelled invoice.
CANCELLED_DATE = r"(?<=\s)[0-9]{1,2}\. ?\S+ ?[0-9]{4}$"
LAST_WORD = r"(?<=\s)\S+$"


def read_cancelled(reader: Reader, blocks: Sequence[Block]) -> list[Block]:
    """Reads the line about the cancelled invoice, and returns the lines below it if they are where they must be.

    The first of `blocks` is the number of the invoice itself.
    """
    number, *run = take_run(blocks)
    if not run or not _read_line(reader, run[0]):
        message = "The invoice is a cancellation, but it does not say which invoice it cancels."
        reader.document.warn("cancelled_invoice_missing", message, number.page)
        return run
    _, cancelled, *others = blocks
    if others and _is_after_space(reader, cancelled, others[0]):
        return others
    return []


def _is_after_space(reader: Reader, before: Block, after: Block) -> bool:
    return reader.frame.is_distance(before.last_top, after.top, SHORTEST_TO_CUSTOMER, LONGEST_TO_CUSTOMER)


def _read_line(reader: Reader, block: Block) -> bool:
    """Reads the line about the invoice that is cancelled: its number and its date."""
    line, *others = block.lines
    entry = split_known(line, labels.CANCELLED_NUMBER)
    day = entry.rest.search(CANCELLED_DATE) if entry else None
    if entry is None or day is None or others:
        return False
    before = entry.rest.within(right=day.left)
    word = before.search(LAST_WORD)
    number = before.within(right=word.left) if word else before
    is_clear = is_value(number) and not has_label(number, labels.CANCELLED_DATE)
    if parse_date(day.text) is None or not is_clear:
        return False
    if not reader.document.label(word, labels.CANCELLED_DATE):
        return False
    reader.document.label(entry.label, labels.CANCELLED_NUMBER)
    reader.document.data.read("cancelled_invoice_number", number)
    reader.document.data.read("cancelled_invoice_date", day, convert=parse_date)
    return True
