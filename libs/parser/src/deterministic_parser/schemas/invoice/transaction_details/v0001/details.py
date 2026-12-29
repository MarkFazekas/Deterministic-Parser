"""Reads the sections with amounts, and checks whether they agree."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.transaction_details.v0001 import labels
from deterministic_parser.schemas.invoice.transaction_details.v0001.activities import read_activities
from deterministic_parser.schemas.invoice.transaction_details.v0001.closing import read_below_amounts
from deterministic_parser.schemas.invoice.transaction_details.v0001.order import Order, read_order
from deterministic_parser.schemas.invoice.transaction_details.v0001.sums import Amounts, find_mistakes
from deterministic_parser.schemas.invoice.transaction_details.v0001.totals import Totals

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Label
    from deterministic_parser.schemas.invoice.transaction_details.v0001.parts import Section, Sheet
    from deterministic_parser.schemas.invoice.transaction_details.v0001.top import Paid

NO_ORDER = Order([], None)


def read_amounts(sheet: Sheet, sections: Mapping[Label, Section], paid: Paid, note: str) -> None:
    """Reads the activity, the order and the details. The first two can be missing."""
    activity = sections.get(labels.ACTIVITY)
    activities = read_activities(sheet, activity, paid.currency) if activity else []
    order = sections.get(labels.ORDER)
    bought = read_order(sheet, order, paid.currency) if order else NO_ORDER
    amounts = sections.get(labels.AMOUNTS)
    if amounts is None:
        return
    totals = Totals(sheet, paid.currency, note)
    others = totals.read(amounts)
    if totals.last_row:
        read_below_amounts(sheet, others, totals.last_row, amounts.below)
    checked = Amounts(paid.amount, activities, bought, totals.amounts)
    for mistake in find_mistakes(checked):
        sheet.document.warn("amounts_do_not_add_up", mistake)
