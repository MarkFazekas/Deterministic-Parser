"""Reads the lines about the customer: the ID and the email address."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.frame import squash, take_run
from deterministic_parser.schemas.invoice.elopage.v0001.reader import Field, join_entry, read_entry, split_known

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader

CUSTOMER_ID = "customer_id"
CUSTOMER_EMAIL = "customer_email"
CUSTOMER_FIELDS: Mapping[str, Label] = MappingProxyType(
    {CUSTOMER_ID: labels.CUSTOMER_ID, CUSTOMER_EMAIL: labels.CUSTOMER_EMAIL},
)


def read_customer(
    reader: Reader,
    blocks: Sequence[Block],
    printed: dict[str, str],
    confirmed: Mapping[str, str],
) -> None:
    """Reads the lines about the customer. Both may be missing."""
    run = take_run(blocks)
    guesses = [_guess_customer_field(reader, block) for block in run]
    # Two lines that look like the ID and the email address confirm each other.
    is_pair = guesses[:2] == [CUSTOMER_ID, CUSTOMER_EMAIL]
    for block, guess in zip(run, guesses, strict=True):
        is_clear = is_pair or _is_confirmed(reader, block, confirmed.get(guess))
        name = _find_customer_field(block)
        if name is None and is_clear:
            name = guess
        if not name or name in printed:
            break
        read_entry(reader, block, Field(name, CUSTOMER_FIELDS[name]), printed)


def _find_customer_field(block: Block) -> str | None:
    for name, label in CUSTOMER_FIELDS.items():
        if split_known(block.lines[0], label):
            return name
    return None


def _guess_customer_field(reader: Reader, block: Block) -> str:
    """Tells what a line in another language looks like: an ID has only digits, and an email address has an "@"."""
    entry = reader.split(block.lines[0])
    printed = entry.rest.text if entry else ""
    if printed.isdecimal():
        return CUSTOMER_ID
    return CUSTOMER_EMAIL if "@" in printed else ""


def _is_confirmed(reader: Reader, block: Block, expected: str | None) -> bool:
    """Tells whether the payment page has the same text at a known label."""
    entry = reader.split(block.lines[0])
    if entry is None or expected is None:
        return False
    return squash(join_entry(entry, block)) == squash(expected)
