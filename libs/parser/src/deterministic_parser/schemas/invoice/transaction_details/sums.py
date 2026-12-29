"""Checks whether the amounts agree with each other. A contradiction is a warning, and no value is ever corrected."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.sums import ZERO, compare, count_decimals, describe_mismatch, is_rounding

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.sums import Mismatch

# The rows between the purchase and the gross amount. What was paid is negative, so the discount is positive.
PARTS = ("sales_tax", "shipping_amount", "handling_amount", "insurance_amount", "discount")
GROSS = "The gross amount at the top is"
PURCHASE = "the total of the purchase is"


class ActivityRow(NamedTuple):
    """The amounts of a row of the activity."""

    gross: Decimal
    fee: Decimal
    net: Decimal

    @property
    def with_fee(self) -> Decimal:
        """What the net amount should be."""
        return self.gross + self.fee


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

    @property
    def decimals(self) -> int:
        """The number of decimals of all amounts."""
        return count_decimals(self.gross)


def warn_about_mistakes(document: Document, amounts: Amounts) -> None:
    """Warns about everything that does not agree."""
    for mistake in _find_mistakes(amounts):
        document.warn(*mistake)


def _find_mistakes(amounts: Amounts) -> Iterator[Mismatch]:
    yield from _check_activities(amounts)
    yield from _check_order(amounts)
    yield from _check_details(amounts)


def is_product(item: OrderRow) -> bool:
    """Tells whether the subtotal can come from a price that had more decimals than are printed."""
    exact = item.quantity * item.price
    decimals = count_decimals(item.subtotal)
    return is_rounding(exact, item.subtotal, decimals, item.quantity + 1)


def _check_activities(amounts: Amounts) -> Iterator[Mismatch]:
    decimals = amounts.decimals
    for number, activity in enumerate(amounts.activities, start=1):
        with_fee = (f"The gross amount of activity {number} with the fee is", activity.with_fee)
        yield from compare(with_fee, ("its net amount is", activity.net), decimals)
    printed = [row.gross for row in amounts.activities]
    if printed:
        gaps = {abs(gross - amounts.gross): gross for gross in printed}
        nearest = gaps[min(gaps)]
        line = ("the nearest one in the transaction activity is", nearest)
        yield from compare((GROSS, amounts.gross), line, decimals)


def _check_order(amounts: Amounts) -> Iterator[Mismatch]:
    order, decimals = amounts.order, amounts.decimals
    for number, item in enumerate(order.rows, start=1):
        if not is_product(item):
            exact = item.price * item.quantity
            product = (f"The price of item {number} times its quantity is", exact)
            yield describe_mismatch(product, ("its subtotal is", item.subtotal), decimals)
    purchase = amounts.details.get("purchase_total", order.total or ZERO)
    if order == NO_ORDER:
        yield from compare(("The page has no items, so they add up to", ZERO), (PURCHASE, purchase), decimals)
    if order.total is None:
        return
    item_sum = sum((row.subtotal for row in order.rows), ZERO)
    total = ("the total of the order is", order.total)
    yield from compare(("The items add up to", item_sum), total, decimals)
    # The page prints the purchase with or without a minus sign.
    bought = (PURCHASE, abs(purchase))
    yield from compare(("The total of the order is", order.total), bought, decimals)


def _check_details(amounts: Amounts) -> Iterator[Mismatch]:
    details, decimals = amounts.details, amounts.decimals
    gross = (GROSS, amounts.gross)
    repeated = details.get("gross_amount_in_details", details.get("service_amount", amounts.gross))
    yield from compare(gross, ("the one in the details is", repeated), decimals)
    purchase = details.get("purchase_total", amounts.order.total)
    if purchase is not None:
        parts = [details.get(name, ZERO) for name in PARTS]
        rows = sum(parts, ZERO) - abs(purchase)
        yield from compare(gross, ("the rows of the details add up to", rows), decimals)
    with_fee = amounts.gross + details.get("transaction_fee", ZERO)
    net = details.get("net_amount", with_fee)
    yield from compare(("The gross amount with the fee is", with_fee), ("the net amount is", net), decimals)
