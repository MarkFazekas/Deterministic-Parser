"""Checks whether the amounts agree with each other. A contradiction is a warning, and no value is ever corrected."""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schema import Document


ZERO = Decimal(0)
HALF = Decimal("0.5")
# The rows between the purchase and the gross amount. What was paid is negative, so the discount is positive.
PARTS = ("sales_tax", "shipping_amount", "handling_amount", "insurance_amount", "discount")


class ActivityRow(NamedTuple):
    """The amounts of a row of the activity."""

    gross: Decimal
    fee: Decimal
    net: Decimal


class OrderRow(NamedTuple):
    """The amounts of an item."""

    quantity: Decimal
    price: Decimal
    subtotal: Decimal


class Order(NamedTuple):
    """The items and their total."""

    rows: Sequence[OrderRow]
    total: Decimal | None


NO_ORDER = Order((), None)


class Amounts(NamedTuple):
    """All amounts of the page."""

    # The one at the top.
    gross: Decimal
    activities: Sequence[ActivityRow]
    order: Order
    # Those of the details, by their fields.
    details: Mapping[str, Decimal]


def warn_about_mistakes(document: Document, amounts: Amounts) -> None:
    """Warns about everything that does not agree."""
    for mistake in _find_mistakes(amounts):
        document.warn("amounts_do_not_add_up", mistake)


def _find_mistakes(amounts: Amounts) -> Iterator[str]:
    yield from _check_activities(amounts)
    yield from _check_order(amounts)
    yield from _check_details(amounts)


def is_product(item: OrderRow) -> bool:
    """Tells whether the subtotal can come from a price that had more decimals than are printed."""
    _, _, exponent = item.subtotal.as_tuple()
    rounding = HALF.scaleb(int(exponent))
    difference = abs(item.quantity * item.price - item.subtotal)
    return difference <= rounding * (item.quantity + 1)


def _check_activities(amounts: Amounts) -> Iterator[str]:
    for number, activity in enumerate(amounts.activities, start=1):
        if activity.gross + activity.fee != activity.net:
            yield f"The net amount of activity {number} is not its gross amount with the fee."
    printed = {row.gross for row in amounts.activities}
    if printed and amounts.gross not in printed:
        yield "No line of the transaction activity has the gross amount of the page."


def _check_order(amounts: Amounts) -> Iterator[str]:
    order = amounts.order
    for number, item in enumerate(order.rows, start=1):
        if not is_product(item):
            yield f"The subtotal of item {number} is not its price times its quantity."
    purchase = amounts.details.get("purchase_total", ZERO)
    if order == NO_ORDER and purchase:
        yield "The page has a total of the purchase but no items."
    if order.total is None:
        return
    if sum((row.subtotal for row in order.rows), ZERO) != order.total:
        yield "The items do not add up to the total of the order."
    # The page prints the purchase with or without a minus sign.
    if abs(amounts.details.get("purchase_total", order.total)) != order.total:
        yield "The total of the purchase is not that of the order."


def _check_details(amounts: Amounts) -> Iterator[str]:
    gross, details = amounts.gross, amounts.details
    service = details.get("service_amount", gross)
    if details.get("gross_amount_in_details", service) != gross:
        yield "The gross amount in the details is not the one at the top."
    purchase = details.get("purchase_total", amounts.order.total)
    parts = [details.get(name, ZERO) for name in PARTS]
    others = sum(parts, ZERO)
    if purchase is not None and others - abs(purchase) != gross:
        yield "The rows of the details do not add up to the gross amount."
    fee = details.get("transaction_fee", ZERO)
    if details.get("net_amount") not in {None, gross + fee}:
        yield "The net amount is not the gross amount with the fee."
