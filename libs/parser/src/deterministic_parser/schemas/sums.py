"""Checks whether the amounts add up. It allows the differences that the ways of rounding of the layout produce.

`check_row` compares the numbers of an item with a VAT. `describe_mismatch` makes the warning about two numbers that differ, and tells a rounding from a mistake.
"""

from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

ZERO = Decimal(0)
HALF = Decimal("0.5")
PERCENT = Decimal("0.01")
MISTAKE = "amounts_do_not_add_up"
ROUNDING = "rounding_difference"


# A number, and the words before it in a message, such as "The items add up to".
type Named = tuple[str, Decimal]
# How many rounded amounts are in two numbers. An amount that is multiplied can count as a part of one.
type Count = Decimal | int


class Mismatch(NamedTuple):
    """The code and the message of a warning."""

    code: str
    message: str


def is_rounding(first: Decimal, second: Decimal, decimals: int, rounded: Count = 1) -> bool:
    """Tells whether rounding alone can explain the difference of two numbers.

    `rounded` says how many rounded amounts are in them. Each can be half a unit of the last decimal off. An amount that
    is multiplied counts as often as that, such as 0.2 times for a tax of 20 %.
    """
    return abs(first - second).scaleb(decimals) <= HALF * rounded


def describe_mismatch(first: Named, second: Named, decimals: int, rounded: Count = 0) -> Mismatch:
    """Describes two numbers that differ but should be the same.

    It is a mistake, unless the schema says how many amounts are `rounded` and `is_rounding` explains it with them.
    """
    first_words, first_number = first
    second_words, second_number = second
    can_be_rounded = is_rounding(first_number, second_number, decimals, rounded)
    start = f"{first_words} {_print(first_number, decimals)}"
    end = f"{second_words} {_print(second_number, decimals)}"
    return Mismatch(ROUNDING if can_be_rounded else MISTAKE, f"{start}, but {end}.")


def compare(first: Named, second: Named, decimals: int) -> Iterator[Mismatch]:
    """Describes two numbers if they are not exactly the same."""
    if first[1] != second[1]:
        yield describe_mismatch(first, second, decimals)


class Allowed(NamedTuple):
    """How many rounded amounts can explain a difference in a row, which then is a rounding and no mistake.

    Without them, every difference is a mistake. None grows with the quantity.
    """

    # If the VAT is not the rounded one of the net amount.
    vat: Count = 0
    # If the gross amount is not the net amount and the VAT together, but the rounded one of the exact product.
    gross: Count = 0


EXACT = Allowed()


class TaxedRow(NamedTuple):
    """The numbers of an item with a VAT. The gross amount is the net amount and the VAT together."""

    quantity: Decimal
    unit_price: Decimal
    # The rate of the VAT, and the discount below. Both are in percent. A code such as one for an exemption has no rate.
    rate: Decimal | None
    net: Decimal
    vat: Decimal
    gross: Decimal
    discount: Decimal = ZERO

    @property
    def product(self) -> Decimal:
        """The net amount before any rounding. A product of zero agrees with everything, so it proves nothing."""
        return self.quantity * self.unit_price * (1 - self.discount * PERCENT)

    @property
    def part(self) -> Decimal:
        """The rate as a part of the net amount."""
        return (self.rate or ZERO) * PERCENT

    @property
    def possible_vats(self) -> Sequence[Decimal]:
        """The VAT of the printed net amount and that of the exact one. Nothing tells which one the issuer rounds."""
        return (self.net * self.part, self.product * self.part)


def check_row(row: TaxedRow, number: int, decimals: int, allowed: Allowed = EXACT) -> Iterator[Mismatch]:
    """Describes what does not agree in the item with this number."""
    net, product = row.net, row.product
    if not is_rounding(product, net, decimals):
        discount = ", less the discount," if row.discount else ""
        words = f"The unit price of item {number} times its quantity{discount} is"
        yield describe_mismatch((words, product), ("its net amount is", net), decimals)
    yield from check_vat(row, number, decimals, row.possible_vats, allowed)


def check_vat(
    row: TaxedRow, number: int, decimals: int, possible: Sequence[Decimal], allowed: Allowed = EXACT
) -> Iterator[Mismatch]:
    """Describes a VAT that is none of the possible ones, and a gross amount that is not the sum."""
    vat, gross, part = row.vat, row.gross, row.part
    if not any(is_rounding(exact, vat, decimals) for exact in possible):
        expected = (f"The VAT rate of item {number} gives", possible[0])
        rounded = allowed.vat if part else 0
        yield describe_mismatch(expected, ("its VAT is", vat), decimals, rounded)
    added = row.net + vat
    if added != gross:
        both = (f"The net amount and the VAT of item {number} add up to", added)
        from_product = row.product + row.product * part
        is_exact = bool(part) and is_rounding(from_product, gross, decimals)
        rounded = allowed.gross if is_exact else 0
        yield describe_mismatch(both, ("its gross amount is", gross), decimals, rounded)


class ItemAmounts(NamedTuple):
    """The numbers of one item, as far as they are printed."""

    unit_cost: Decimal | None
    quantity: Decimal | None
    amount: Decimal | None

    @property
    def printed(self) -> Decimal:
        """The printed amount, which may be rounded."""
        return self.amount or ZERO

    @property
    def exact(self) -> Decimal:
        """The amount before any rounding."""
        if self.unit_cost is None or self.quantity is None:
            return self.printed
        return self.unit_cost * self.quantity

    def is_product(self, decimals: int) -> bool:
        """Tells whether all three are printed and the amount is the unit cost times the quantity."""
        is_complete = None not in {self.unit_cost, self.quantity, self.amount}
        return is_complete and is_rounding(self.printed, self.exact, decimals)


class Sums:
    """The items and the total of an invoice, with which the other amounts have to agree."""

    def __init__(self, items: Sequence[ItemAmounts], total: Decimal, decimals: int) -> None:
        """Takes the number of decimals to which the invoice rounds."""
        self._items = items
        self._total = total
        self._decimals = decimals
        # Each line can be rounded before it is added, or only the sum of all.
        rounded_first = sum((item.printed for item in items), ZERO)
        rounded_last = sum((item.exact for item in items), ZERO)
        self._item_sums = (rounded_first, rounded_last)

    @property
    def are_items_read(self) -> bool:
        """Tells whether the amount of each item is known. Otherwise, their sum says nothing."""
        return all(item.amount is not None for item in self._items)

    def find_item_mistakes(self) -> Iterator[Mismatch]:
        """Describes each item whose amount is not its unit cost times its quantity."""
        for number, item in enumerate(self._items, start=1):
            # An amount may also be printed with all its decimals.
            decimals = max(self._decimals, count_decimals(item.printed))
            is_right = is_rounding(item.printed, item.exact, decimals)
            if item.amount is not None and not is_right:
                product = (f"The unit cost of item {number} times its quantity is", item.exact)
                yield describe_mismatch(product, ("its amount is", item.printed), self._decimals)

    def find_mistakes(self, amounts: Mapping[str, Decimal]) -> Iterator[Mismatch]:
        """Describes what does not agree in the rows between the items and the total. A missing row counts as zero."""
        subtotal = amounts.get("subtotal", ZERO)
        discount = amounts.get("discount", ZERO)
        rate = amounts.get("tax_rate", ZERO) * PERCENT
        tax = amounts.get("tax", ZERO)
        shipping = amounts.get("shipping", ZERO)
        yield from self._check_items(subtotal)
        # The tax and the total come from the rounded amounts or from the exact ones.
        taxed = [each + discount for each in (subtotal, *self._item_sums)]
        if not self._agrees(tax, (base * rate for base in taxed)):
            exact = ("The tax rate of the subtotal and the discount gives", taxed[0] * rate)
            yield describe_mismatch(exact, ("the tax is", tax), self._decimals)
        totals = [base + base * rate + shipping for base in taxed]
        printed_sum = subtotal + discount + tax + shipping
        if self._total != printed_sum and not self._agrees(self._total, totals):
            rows = ("The amounts add up to", printed_sum)
            yield describe_mismatch(rows, ("the total is", self._total), self._decimals)

    def _check_items(self, subtotal: Decimal) -> Iterator[Mismatch]:
        if not self._agrees(subtotal, self._item_sums):
            items = ("The rows above the subtotal add up to", self._item_sums[0])
            yield describe_mismatch(items, ("the subtotal is", subtotal), self._decimals)

    def _agrees(self, printed: Decimal, candidates: Iterable[Decimal]) -> bool:
        return any(is_rounding(printed, exact, self._decimals) for exact in candidates)


def count_decimals(number: Decimal) -> int:
    """Counts the digits after the decimal point."""
    # Without the format, a very small number would be written with an exponent.
    _, _, fraction = f"{number:f}".partition(".")
    return len(fraction)


def _print(number: Decimal, decimals: int) -> str:
    """Prints a number with the usual number of decimals, or with more if it has them."""
    count = max(decimals, count_decimals(number.normalize()))
    return f"{number:.{count}f}"
