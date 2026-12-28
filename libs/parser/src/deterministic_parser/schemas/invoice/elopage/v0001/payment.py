"""Reads the last page, which has the details of the payment: two lists with a label beside each value."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.bank import read_bank
from deterministic_parser.schemas.invoice.elopage.v0001.dates import CLOCK, parse_time
from deterministic_parser.schemas.invoice.elopage.v0001.frame import LARGE, RIGHT, Zone
from deterministic_parser.schemas.invoice.elopage.v0001.payment_rows import (
    LEFT_LABELS,
    find_left_texts,
    find_right_rows,
    put_beside,
)
from deterministic_parser.schemas.invoice.elopage.v0001.reader import split_known
from deterministic_parser.schemas.invoice.elopage.v0001.repeated import Repeated, find_field

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block, Frame
    from deterministic_parser.schemas.invoice.elopage.v0001.payment_rows import Row
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader

    # The numbers of the first page, by the names of their fields.
    Printed = Mapping[str, str]

HEADING = Zone((-5, 250), LARGE, (0, None))
UPDATED = Zone((250, 510), LARGE, (None, RIGHT))
RECEIVED = "payment_received_on"
TRANSACTION = "transaction_id"
LEFT_FIELDS: Mapping[str, Label] = MappingProxyType(
    {RECEIVED: labels.RECEIVED, TRANSACTION: labels.TRANSACTION, "payment_method": labels.METHOD},
)


class _Update(NamedTuple):
    """The last change of the payment: the label, the date and the time."""

    label: Text
    day: Text
    clock: Text


def is_payment_page(frame: Frame, lines: Sequence[Text]) -> bool:
    """Tells whether a page starts with the heading of the payment details."""
    return bool(frame.take(lines[:1], HEADING))


def list_confirmed(frame: Frame, lines: Sequence[Text]) -> dict[str, str]:
    """Lists the texts at the known labels, before anything is read."""
    confirmed: dict[str, str] = {}
    for label, block in find_right_rows(frame, lines):
        name = find_field(label)
        if name and block:
            confirmed.setdefault(name, block.text)
    return confirmed


def find_update_date(frame: Frame, lines: Sequence[Text]) -> str:
    """Finds the date of the last change as it is printed, before anything is read."""
    update = _find_update(frame, lines)
    return update.day.text.removesuffix(",") if update else ""


def _find_update(frame: Frame, lines: Sequence[Text]) -> _Update | None:
    """Finds the last change, which stands beside the heading."""
    for text in frame.take(lines[:1], UPDATED):
        entry = split_known(text, labels.UPDATED)
        clock = entry.rest.search(CLOCK) if entry else None
        if entry and clock:
            return _Update(entry.label, entry.rest.within(right=clock.left), clock)
    return None


def read_payment(reader: Reader, lines: Sequence[Text], printed: Printed, total: Money) -> None:
    """Reads the page. Some of it repeats `printed` and `total`, which are what the first page says."""
    first, *others = lines
    heading = reader.frame.take([first], HEADING)[0]
    if not reader.claim(heading, labels.PAYMENT):
        return
    update = _find_update(reader.frame, lines)
    if update:
        _read_update(reader, update)
    _read_left(reader, others)
    repeated = Repeated(printed, total, set())
    for label, block in find_right_rows(reader.frame, others):
        repeated.read(reader, label, block)


def _read_update(reader: Reader, update: _Update) -> None:
    reader.document.label(update.label, labels.UPDATED)
    reader.document.data.read("payment_updated_on", update.day, convert=reader.parse_update_date)
    reader.document.data.read("payment_updated_at", update.clock, convert=parse_time)


def _read_left(reader: Reader, lines: Sequence[Text]) -> None:
    frame = reader.frame
    blocks = find_left_texts(frame, lines)
    rows = put_beside(frame, frame.take(lines, LEFT_LABELS), blocks)
    waiting = dict(LEFT_FIELDS)
    guesses = _guess_left_fields(reader, rows)
    for place, (label, block) in enumerate(rows):
        if labels.BANK.is_known(label.text):
            read_bank(reader, label, blocks)
            continue
        name = _find_left_field(label) or guesses.get(place)
        field = waiting.pop(name, None) if name else None
        if name and field and reader.claim(label, field) and block:
            _read_left_field(reader, name, block)


def _read_left_field(reader: Reader, name: str, block: Block) -> None:
    if name == RECEIVED:
        reader.document.data.read(name, *block.lines, convert=reader.parse_date)
    else:
        reader.read(name, *block.lines)


def _find_left_field(label: Text) -> str | None:
    for name, known in LEFT_FIELDS.items():
        if known.is_known(label.text):
            return name
    return None


def _guess_left_fields(reader: Reader, rows: Sequence[Row]) -> dict[int, str]:
    """Finds the fields of labels in another language by the place of their rows.

    Above the known label of the payment method, there is only the date of the payment, or that and the transaction ID.
    """
    texts: list[str] = []
    for label, block in rows:
        if labels.METHOD.is_known(label.text):
            return _name_texts(reader, texts) if reader.is_foreign else {}
        texts.append(block.text if block else "")
    return {}


def _name_texts(reader: Reader, texts: Sequence[str]) -> dict[int, str]:
    """Names the texts above the payment method, if there are only a date and perhaps a number."""
    kinds = [reader.parse_date(text) is not None for text in texts]
    if kinds == [True]:
        return {0: RECEIVED}
    if kinds == [True, False] and texts[1].isdecimal():
        return {0: RECEIVED, 1: TRANSACTION}
    return {}
