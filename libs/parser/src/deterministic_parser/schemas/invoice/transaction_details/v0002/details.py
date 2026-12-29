"""Reads the sections with amounts, and checks whether they agree."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.transaction_details import labels
from deterministic_parser.schemas.invoice.transaction_details.order import read_order
from deterministic_parser.schemas.invoice.transaction_details.sums import NO_ORDER, Amounts, warn_about_mistakes
from deterministic_parser.schemas.invoice.transaction_details.totals import Totals

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Label
    from deterministic_parser.schemas.invoice.transaction_details.parts import Section, Sheet
    from deterministic_parser.schemas.invoice.transaction_details.top import Paid


def read_amounts(sheet: Sheet, sections: Mapping[Label, Section], paid: Paid) -> None:
    """Reads the order, which can be missing, and the details of the amount."""
    order = sections.get(labels.ORDER)
    bought = read_order(sheet, order, paid.currency) if order else NO_ORDER
    totals = Totals(sheet, paid.currency, paid.currency.parse_paid)
    amounts = sections.get(labels.AMOUNTS)
    if amounts:
        totals.read(amounts)
        checked = Amounts(paid.amount, (), bought, totals.amounts)
        warn_about_mistakes(sheet.document, checked)
