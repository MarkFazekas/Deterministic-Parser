"""Understands all numbers of the items and the summary before any of them is read."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001.mistakes import ItemNumbers, Numbers, Rate, Sums
from deterministic_parser.schemas.invoice.billsoft.v0001.values import (
    CODE,
    MEANING,
    NUMBER,
    Money,
    parse_exact,
    parse_rate,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.summary import Amounts, Summary
    from deterministic_parser.schemas.invoice.billsoft.v0001.table import Cells, Row

# Such as "pcs". A number behind a space is a text of its own, and so is a second label.
UNIT = r"^[^\W\d_](?:(?! [0-9])[^:])*$"


class Item(NamedTuple):
    """A row whose numbers are all understood."""

    row: Row
    quantity: Text
    unit: Text | None
    numbers: ItemNumbers


class Group(NamedTuple):
    """The amounts of a rate or a code, which are all understood."""

    # The code or the rate.
    printed: Text
    # What the code stands for, in brackets.
    meaning: Text | None
    row: Amounts
    rate: Rate
    sums: Sums


def understand_item(row: Row, money: Money) -> Item | None:
    """Understands an item, or nothing if one of its values does not have its form."""
    cells = row.cells
    quantity = cells.quantity.search(f"^{NUMBER}") if cells else None
    if cells is None or quantity is None:
        return None
    unit = cells.quantity.leave_out(quantity) or None
    rate = parse_vat_rate(cells.vat_rate)
    sums = _understand_sums((cells.net, cells.vat, cells.gross), money)
    is_unusual = unit is not None and unit.search(UNIT) is None
    if is_unusual or rate is None or sums is None:
        return None
    numbers = _understand_numbers(quantity, cells, rate, sums)
    return Item(row, quantity, unit, numbers) if numbers else None


def _understand_numbers(quantity: Text, cells: Cells, rate: Rate, sums: Sums) -> ItemNumbers | None:
    count = parse_exact(quantity.text)
    unit_price = parse_exact(cells.unit_price.text)
    discount = parse_rate(cells.discount.text)
    if count is None or discount is None or unit_price is None:
        return None
    return ItemNumbers(count, discount, unit_price, rate, sums)


def understand_group(row: Amounts, money: Money) -> Group | None:
    """Understands the amounts of a rate, or of a code with its meaning."""
    meaning = row.name.search(MEANING)
    printed = row.name.leave_out(meaning) if meaning else row.name
    rate = parse_vat_rate(printed)
    sums = _understand_sums(row[1:], money)
    if rate is None or sums is None:
        return None
    # A rate has no meaning in brackets.
    is_unusual = meaning is not None and rate.code is None
    return None if is_unusual else Group(printed, meaning, row, rate, sums)


def understand_all(
    items: Sequence[Item | None],
    groups: Sequence[Group | None],
    summary: Summary,
    money: Money,
) -> Numbers | None:
    """Collects all numbers, if every one is understood. Otherwise, the sums say nothing."""
    clear_items = _keep_all(items)
    clear_groups = _keep_all(groups)
    totals = _understand_sums(summary.total[1:], money)
    if clear_items is None or clear_groups is None or totals is None:
        return None
    return Numbers(
        items=[item.numbers for item in clear_items],
        groups=[(group.rate, group.sums) for group in clear_groups],
        totals=totals,
        payable=money.amount,
        decimals=money.decimals,
    )


def parse_vat_rate(printed: Text) -> Rate | None:
    """Understands a rate such as "20 %" or a code such as "NTR"."""
    rate = parse_rate(printed.text)
    if rate is not None:
        return Rate(rate, None)
    is_code = printed.search(f"^{CODE}$") is not None
    return Rate(None, printed.text) if is_code else None


def _understand_sums(cells: Sequence[Text], money: Money) -> Sums | None:
    """Understands three amounts. Only the last one has the currency."""
    *others, gross = cells
    parsed = [money.parse(cell.text) for cell in others]
    parsed.append(money.parse_with_symbol(gross.text))
    amounts = _keep_all(parsed)
    return Sums(*amounts) if amounts else None


def _keep_all[Part](parts: Sequence[Part | None]) -> Sequence[Part] | None:
    """Returns the parts if none of them is missing."""
    found = [part for part in parts if part is not None]
    is_whole = len(found) == len(parts)
    return found if is_whole else None
