"""Reads the bank account in the details of the payment."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
from deterministic_parser.schemas.invoice.elopage.v0001.reader import split_known
from deterministic_parser.schemas.invoice.elopage.v0001.rows import find_beside

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader

IBAN = "bank_iban"
FIELDS: Mapping[str, Label] = MappingProxyType(
    {
        "bank_recipient": labels.RECIPIENT,
        IBAN: labels.IBAN,
        "bank_bic": labels.BIC,
    }
)


def read_bank(reader: Reader, label: Text, blocks: Iterable[Block]) -> None:
    """Reads the numbers of the account. The label stands beside the first of them, and they have labels too."""
    first_lines = [Block(block.lines[:1]) for block in blocks]
    first = find_beside(reader.frame, Block((label,)), first_lines)
    if first is None:
        return
    reader.document.label(label, labels.BANK)
    waiting = set(FIELDS)
    for block in blocks:
        name = _find_field(block.lines[0])
        if name in waiting and block.top >= first.top:
            _read_field(reader, block, name)
            waiting.remove(name)


def _find_field(line: Text) -> str | None:
    for name, known in FIELDS.items():
        if split_known(line, known):
            return name
    return None


def _read_field(reader: Reader, block: Block, name: str) -> None:
    known = FIELDS[name]
    first, *others = block.lines
    entry = split_known(first, known)
    if entry is None:
        return
    reader.document.label(entry.label, known)
    printed = reader.document.data.read(name, entry.rest, *others)
    if name == IBAN and printed and not is_valid_iban(printed):
        message = "The IBAN is not valid: its check digits or its form are wrong. It is returned as it is printed."
        reader.document.warn("invalid_iban", message, block.page)
