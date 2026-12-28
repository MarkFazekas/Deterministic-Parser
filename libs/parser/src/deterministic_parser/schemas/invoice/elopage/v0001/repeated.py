"""Reads the second list of the payment details, most of which repeats what the first page says."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import can_stand_for
from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.amounts import parse_money
from deterministic_parser.schemas.invoice.elopage.v0001.customer import CUSTOMER_FIELDS
from deterministic_parser.schemas.invoice.elopage.v0001.frame import squash
from deterministic_parser.schemas.invoice.elopage.v0001.reference import DAY, NUMBER

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader

TOTAL = "total"
STATUS = "payment_status"
FIELDS: Mapping[str, Label] = MappingProxyType(
    {
        **CUSTOMER_FIELDS,
        NUMBER: labels.INVOICE_NUMBER,
        DAY: labels.INVOICE_DATE,
        TOTAL: labels.TOTAL,
        STATUS: labels.STATUS,
    }
)


class Repeated(NamedTuple):
    """What the first page says, and the labels that are read already."""

    printed: Mapping[str, str]
    total: Money
    found: set[str]

    def read(self, reader: Reader, label: Text, block: Block | None) -> None:
        """Reads a label and the text beside it. What the first page has too must be the same."""
        name = find_field(label) or self._guess_field(reader, block)
        if name is None or name in self.found:
            return
        self.found.add(name)
        if reader.claim(label, FIELDS[name]) and block:
            self._read_field(reader, name, block)

    def _read_field(self, reader: Reader, name: str, block: Block) -> None:
        # The first page never has the status, and may leave out the customer.
        may_be_new = name == STATUS or name in CUSTOMER_FIELDS
        if may_be_new and not self.printed.get(name):
            reader.read(name, *block.lines)
        elif self._is_same(name, block):
            for line in block.lines:
                reader.document.fixed_text(line, line.text)

    def _guess_field(self, reader: Reader, block: Block | None) -> str | None:
        """Finds the field of a label in another language by its text, which the first page has too."""
        if not reader.is_foreign or block is None:
            return None
        names = [name for name in self.printed if self._is_same(name, block)]
        return names[0] if len(names) == 1 else None

    def _is_same(self, name: str, block: Block) -> bool:
        if name != TOTAL:
            printed = self.printed.get(name, "")
            return squash(printed) == squash(block.text)
        money = parse_money(block.text)
        if money is None or money.amount != self.total.amount:
            return False
        symbol = self.total.symbol
        return money.symbol == symbol or can_stand_for(symbol, money.symbol)


def find_field(label: Text) -> str | None:
    """Finds the field of a known label."""
    for name, known in FIELDS.items():
        if known.is_known(label.text):
            return name
    return None
