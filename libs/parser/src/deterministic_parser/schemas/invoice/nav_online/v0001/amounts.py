"""Understands all amounts of a document, which have the decimals of its currency."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import count_usual_decimals
from deterministic_parser.schemas.invoice.nav_online.v0001.values import (
    VatRate,
    parse_amount,
    parse_money,
    parse_quantity,
    parse_vat_rate,
)
from deterministic_parser.schemas.sums import TaxedRow

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.summary import Summary
    from deterministic_parser.schemas.invoice.nav_online.v0001.table import Cells


class ItemAmounts(NamedTuple):
    """The numbers of an item."""

    vat_rate: VatRate
    quantity: Decimal
    unit_price: Decimal
    vat: Decimal
    net: Decimal
    gross: Decimal

    @property
    def row(self) -> TaxedRow:
        """The numbers that are checked together."""
        amounts = (self.net, self.vat, self.gross)
        return TaxedRow(self.quantity, self.unit_price, self.vat_rate.rate, *amounts)


class Totals(NamedTuple):
    """The numbers of the summary."""

    groups: Sequence[tuple[VatRate, Decimal]]
    net: Decimal
    vat: Decimal
    gross: Decimal
    payable: Decimal


class Notation(NamedTuple):
    """How the amounts of a document are printed."""

    currency: str

    @property
    def decimals(self) -> int:
        """The number of the decimals, which are always printed, also those of the forint."""
        return count_usual_decimals(self.currency)

    def parse_amount(self, text: str) -> Decimal | None:
        """Understands an amount of an item."""
        return parse_amount(text, self.decimals)

    def parse_price(self, text: str) -> Decimal | None:
        """Understands a unit price, which can have more decimals than an amount."""
        return parse_quantity(text, self.decimals)

    def parse_total(self, text: str) -> Decimal | None:
        """Understands an amount of the summary."""
        return parse_money(text, self.currency, self.decimals)

    def parse_items(self, rows: Sequence[Cells]) -> Sequence[ItemAmounts] | None:
        """Understands the items, if all of them are clear. Otherwise, their sum says nothing."""
        items = [self._parse_item(cells) for cells in rows]
        clear = [item for item in items if item]
        return clear if len(clear) == len(items) else None

    def parse_summary(self, summary: Summary) -> Totals | None:
        """Understands the numbers of the summary, if all of them are clear."""
        amounts = self._parse_totals(row.amount for row in summary.totals)
        vat_amounts = self._parse_totals(group.amount for group in summary.groups)
        rates = _keep_all([parse_vat_rate(group.rate.text) for group in summary.groups])
        if amounts is None or vat_amounts is None or rates is None:
            return None
        return Totals(list(zip(rates, vat_amounts, strict=True)), *amounts)

    def _parse_totals(self, printed: Iterable[Text]) -> Sequence[Decimal] | None:
        return _keep_all([self.parse_total(amount.text) for amount in printed])

    def _parse_item(self, cells: Cells) -> ItemAmounts | None:
        vat_rate = parse_vat_rate(cells.vat_rate.text)
        amounts = (cells.vat_amount, cells.net_amount, cells.gross_amount)
        numbers = [parse_quantity(cells.quantity.text)]
        numbers.append(self.parse_price(cells.unit_price.text))
        numbers += [self.parse_amount(amount.text) for amount in amounts]
        clear = _keep_all(numbers)
        if vat_rate is None or clear is None:
            return None
        return ItemAmounts(vat_rate, *clear)


def _keep_all[Part](parts: Sequence[Part | None]) -> Sequence[Part] | None:
    """Returns the parts if none of them is missing."""
    found = [part for part in parts if part is not None]
    return found if len(found) == len(parts) else None
