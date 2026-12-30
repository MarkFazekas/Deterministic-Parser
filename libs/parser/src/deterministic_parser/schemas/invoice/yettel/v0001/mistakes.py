"""Warns about amounts and dates that do not agree.

The program cuts off the last decimals of an item, but rounds the VAT of a sum. So the VAT of the items and that of their
sum can differ. Each check calculates what the program does, so no allowed difference grows with the number of items.
"""

from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.yettel.v0001.records import Amounts, add_up
from deterministic_parser.schemas.invoice.yettel.v0001.values import DECIMALS
from deterministic_parser.schemas.invoice.yettel.v0001.vat import CENT, PERCENT, ZERO, add_by_tax, add_vats, get_vat
from deterministic_parser.schemas.sums import MISTAKE, ROUNDING, Mismatch, compare, describe_mismatch

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.yettel.v0001.records import (
        Advance,
        Balance,
        Bill,
        ItemRecord,
        Phone,
        RateRecord,
        TaxGroup,
    )
    from deterministic_parser.schemas.sums import Named

# As in `Amounts`.
KINDS = ("net amount", "VAT", "gross amount")
WHOLE = Decimal(1)
# In halves of the last decimal, as `describe_mismatch` counts: one cent, whatever the item costs.
ONE_CENT = 2


class Words(NamedTuple):
    """What stands before the two numbers of a message. The kind of the amount goes between, such as "net amount"."""

    first: str
    second: str


def check_phone(document: Document, phone: Phone) -> None:
    """Checks the items of a phone number and its sums."""
    for number, item in enumerate(phone.items, start=1):
        for mismatch in _check_item(item, number):
            document.warn(mismatch.code, mismatch.message, item.line)
    _warn(document, _check_sums(phone), phone.page)
    for advance in phone.advances:
        _warn(document, _check_advance(phone.number, advance), phone.page)


def check_rates(document: Document, rates: Sequence[RateRecord], phones: Sequence[Phone]) -> None:
    """Checks the VAT summary against the items."""
    page = rates[-1].line.page
    for rate in rates:
        _warn(document, _check_rate(rate, phones), rate.line.page)
    _warn(document, _check_bases(rates, phones), page)
    total = ("The VAT of all rates adds up to", sum((record.vat for record in rates), ZERO))
    vat_of_phones = add_up([phone.telecom for phone in phones]).vat
    _warn(document, compare(total, ("that of the phone numbers adds up to", vat_of_phones), DECIMALS), page)


def check_bill(document: Document, bill: Bill, phones: Sequence[Phone]) -> None:
    """Checks the amounts of the first page."""
    fees = add_up([phone.telecom for phone in phones])
    changes = add_up([change for phone in phones for change in phone.changes])
    exact = add_up([bill.amounts, *bill.changes])
    fee_words = Words("The {} of the phone numbers adds up to", "that of the first page is")
    change_words = Words("The {} of the changes of the phone numbers adds up to", "that of the first page is")
    mismatches = (
        *_compare_all(fee_words, fees, bill.amounts),
        *_compare_all(change_words, changes, add_up(bill.changes)),
        *_check_gross("the period", bill.amounts),
        *_check_gross("the amount to pay", bill.payable),
        *_check_rounding("net amount", exact.net, bill.payable.net),
        *_check_rounding("VAT", exact.vat, bill.payable.vat),
    )
    _warn(document, mismatches, 1)


def check_balance(document: Document, balance: Balance, bill: Bill) -> None:
    """Checks the settlement."""
    paid = ("The previous balance and the payments add up to", sum(balance.payments, balance.previous))
    closing = ("The remaining balance and that of this invoice add up to", balance.remaining + balance.current)
    mismatches = (
        *compare(paid, ("the remaining balance is", balance.remaining), DECIMALS),
        *compare(("The amount to pay is", bill.total), ("the balance of this invoice is", balance.current), DECIMALS),
        *compare(closing, ("the closing balance is", balance.closing), DECIMALS),
    )
    _warn(document, mismatches, balance.page)


def _check_rate(rate: RateRecord, phones: Sequence[Phone]) -> Iterator[Mismatch]:
    """Compares the VAT with that of the base, or with the sum of those of the phone numbers, each rounded."""
    if rate.vat == add_vats(rate.tax, phones):
        return
    exact = get_vat(rate.net, rate.tax)
    vat = (f"The VAT of {_name(rate.tax)} is", exact)
    yield from compare(vat, ("the VAT summary has", rate.vat), DECIMALS)


def _check_bases(rates: Sequence[RateRecord], phones: Sequence[Phone]) -> Iterator[Mismatch]:
    """Compares the VAT bases with the items. A rate without a row has none, and a second row is one too many."""
    bases = add_by_tax([item for phone in phones for item in phone.items])
    printed = [(rate.tax, rate.net) for rate in rates]
    taxes = {tax for tax, _ in printed}
    absent = [(tax, ZERO) for tax in bases if tax not in taxes]
    for tax, net in (*printed, *absent):
        base = (f"The net amounts of the items with {_name(tax)} add up to", bases.get(tax, ZERO))
        yield from compare(base, ("the VAT base in the summary is", net), DECIMALS)


def _check_item(item: ItemRecord, number: int) -> Iterator[Mismatch]:
    """Compares an item with what the program calculates: it cuts off the gross amount, and then the VAT in it."""
    with_vat = PERCENT + item.tax.rate
    amounts = item.amounts
    quantity = item.quantity
    # The division is the last step, because the cut makes a cent of the smallest loss before it.
    divisor = PERCENT * (quantity.month_days or 1)
    gross = _cut(quantity.number * item.unit_price * with_vat / divisor)
    vat = _cut(amounts.gross * item.tax.rate / with_vat)
    product = (f"The unit price of item {number} times its quantity is with the VAT", gross)
    part = (f"The VAT in the gross amount of item {number} is", vat)
    yield from _compare_nearly(product, ("its gross amount is", amounts.gross))
    yield from _compare_nearly(part, ("its VAT is", amounts.vat))
    yield from _check_gross(f"item {number}", amounts)


def _check_sums(phone: Phone) -> Iterator[Mismatch]:
    number = phone.number
    items = add_up([item.amounts for item in phone.items])
    fees = add_up([phone.telecom, *phone.changes])
    net = (f"The net amount of the items of {number} is", phone.items_total.net)
    yield from _compare_all(
        Words(f"The {{}} of the items of {number} adds up to", "their total is"), items, phone.items_total
    )
    yield from compare(net, ("that of its telecom services is", phone.telecom.net), DECIMALS)
    yield from _check_vat(phone)
    yield from _check_gross(f"the telecom services of {number}", phone.telecom)
    yield from _compare_all(Words(f"The {{}} of all rows of {number} adds up to", "their total is"), fees, phone.fees)


def _check_advance(number: str, advance: Advance) -> Iterator[Mismatch]:
    name = f"the advance left of {number}"
    vat = (f"The VAT of {name} is", get_vat(advance.amounts.net, advance.tax))
    yield from _compare_nearly(vat, ("that in its row is", advance.amounts.vat))
    yield from _check_gross(name, advance.amounts)


def _check_vat(phone: Phone) -> Iterator[Mismatch]:
    """Compares the VAT of the items, each cut off, with that of the telecom services, which is rounded once.

    The net amounts of the items prove the second one. Then a difference of more than a cent is only reported.
    """
    items, telecom = phone.items_total.vat, phone.telecom.vat
    bases = add_by_tax(phone.items)
    exact = map(get_vat, bases.values(), bases, strict=True)
    is_proven = telecom == sum(exact, ZERO)
    limit = CENT if is_proven else ZERO
    if abs(items - telecom) <= limit:
        return
    first = (f"The VAT of the items of {phone.number} adds up to", items)
    mismatch = describe_mismatch(first, ("the VAT of its telecom services is", telecom), DECIMALS)
    yield Mismatch(ROUNDING if is_proven else MISTAKE, mismatch.message)


def _check_gross(name: str, amounts: Amounts) -> Iterator[Mismatch]:
    added = (f"The net amount and the VAT of {name} add up to", amounts.net + amounts.vat)
    return compare(added, ("the gross amount is", amounts.gross), DECIMALS)


def _check_rounding(name: str, exact: Decimal, printed: Decimal) -> Iterator[Mismatch]:
    """Compares a part of the amount to pay with the exact one, or with the nearest whole number."""
    if printed == exact.quantize(WHOLE, ROUND_HALF_UP):
        return
    first = (f"The {name} of the period is", exact)
    yield from compare(first, ("that of the amount to pay is", printed), DECIMALS)


def _compare_all(words: Words, first: Amounts, second: Amounts) -> Iterator[Mismatch]:
    for name, one, other in zip(KINDS, first, second, strict=True):
        named = (words.first.format(name), one)
        yield from compare(named, (words.second, other), DECIMALS)


def _compare_nearly(first: Named, second: Named) -> Iterator[Mismatch]:
    """Describes two numbers that differ. One cent is a rounding, and more is a mistake."""
    if first[1] != second[1]:
        yield describe_mismatch(first, second, DECIMALS, ONE_CENT)


def _name(tax: TaxGroup) -> str:
    return f"{tax.rate}% {tax.classification}"


def _cut(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, ROUND_DOWN)


def _warn(document: Document, mismatches: Iterable[Mismatch], page: int) -> None:
    for mismatch in mismatches:
        document.warn(mismatch.code, mismatch.message, page)
