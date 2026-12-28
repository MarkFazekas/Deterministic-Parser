"""Reads the rows between the items and the total, and the total itself."""

from itertools import pairwise, product
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.currencies import find_currency
from deterministic_parser.schemas.invoice.wise_web.v0001.amounts import (
    Money,
    parse_money,
    parse_number,
    parse_percentage,
)
from deterministic_parser.schemas.invoice.wise_web.v0001.sums import Sums, count_decimals

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_web.v0001.sums import ItemAmounts
    from deterministic_parser.schemas.invoice.wise_web.v0001.table import Table

TOTAL = Label("total", "INVOICE TOTAL")
TAX_RATE = "tax_rate"
# In the order in which they are printed. The discount disappears when it is empty.
ROWS: Mapping[str, Label] = MappingProxyType(
    {
        "subtotal": Label("subtotal", "SUBTOTAL"),
        "discount": Label("discount", "DISCOUNT"),
        TAX_RATE: Label("tax rate", "(TAX RATE)"),
        "tax": Label("tax", "TAX"),
        "shipping": Label("shipping", "SHIPPING"),
    }
)
ORDER = tuple(ROWS)
MONEY_ROWS = ("subtotal", "discount", "tax", "shipping")
TOTAL_LABELS = (*ROWS.values(), TOTAL)
# These are rounded to whole numbers.
WHOLE_CURRENCIES = frozenset(("JPY", "KRW", "VND", "CLP", "ISK", "¥", "₩"))
USUAL_DECIMALS = 2

# A label and an amount.
ROW_PARTS = 2

# The field that each row is, or nothing where that is not known.
Names = tuple[str | None, ...]


class Row(NamedTuple):
    """A row whose amount is understood."""

    label: Text
    amount: Text
    number: Decimal
    is_percentage: bool

    @property
    def choices(self) -> Names:
        """The fields that it may be. A row with an unknown label may also be something that is not known at all."""
        # Without a known label, the sign is all that tells a discount from other rows.
        refused = "shipping" if self.number < 0 else "discount"
        fitting = (TAX_RATE,) if self.is_percentage else MONEY_ROWS
        wording = self.label.text
        known = [name for name in fitting if ROWS[name].is_known(wording)]
        if known:
            return tuple(known)
        return (None, *(name for name in fitting if name != refused))


class Total(NamedTuple):
    """The total, and the number of lines above it."""

    line_count: int
    label: Text
    amount: Text
    money: Money

    @property
    def currency(self) -> str | None:
        """The currency, if the symbol says for certain which one it is."""
        return find_currency(self.money.symbol)


def is_above_totals(table: Table, line: Text) -> bool:
    """Tells whether a line belongs to the items: in the totals, an amount with a currency stands beside a label."""
    cells = table.take_right_side(line).cells
    if len(cells) != ROW_PARTS:
        return True
    label, amount = cells
    is_item = parse_number(label.text) is not None
    return is_item or parse_money(amount.text) is None


def find_total(lines: Sequence[Text], table: Table) -> Total:
    """Finds the total: an amount alone on its line, below a label that is also alone. Both end where the table ends."""
    sides = enumerate(map(table.take_right_side, lines))
    filled = [(index, side) for index, side in sides if side]
    for (_, label), (index, amount) in pairwise(filled):
        money = parse_money(amount.text)
        if money and _is_alone(label, table) and _is_alone(amount, table):
            return Total(index, label, amount, money)
    message = "The total is missing"
    raise SchemaError(message)


def read_totals(document: Document, rows: Sequence[Row], total: Total, items: Sequence[ItemAmounts]) -> None:
    """Reads the rows and the total, and warns if the amounts do not add up."""
    sums = Sums(items, total.money.amount, _find_decimals(rows, total))
    amounts: dict[str, Decimal] = {}
    names = _find_names(rows, total, sums)
    for row, name in zip(rows, names, strict=True):
        if name is None or name in amounts:
            continue
        if document.label_by_place(row.label, ROWS[name]):
            amounts[name] = row.number
            _read_number(document, name, row.amount, row.number)
    mistakes = list(sums.find_mistakes(amounts))
    # An unknown label can also be that of another amount, such as a deposit.
    if not mistakes or TOTAL.is_known(total.label.text):
        _read_total(document, total)
    for mistake in (*sums.find_item_mistakes(), *mistakes):
        document.warn("amounts_do_not_add_up", mistake)


def find_rows(lines: Sequence[Text], total: Total, table: Table) -> list[Row]:
    """Finds the rows above the total whose amounts are understood."""
    sides = map(table.take_right_side, lines[: total.line_count])
    rows = (_understand(side.cells, total.currency) for side in sides)
    return list(filter(None, rows))


def _understand(cells: Sequence[Text], currency: str | None) -> Row | None:
    """Understands a row, unless its currency is certainly another one than that of the total."""
    if len(cells) != ROW_PARTS:
        return None
    label, amount = cells
    percentage = parse_percentage(amount.text)
    if percentage is not None:
        return Row(label, amount, percentage, is_percentage=True)
    money = parse_money(amount.text)
    if money is None or find_currency(money.symbol) not in {None, currency}:
        return None
    return Row(label, amount, money.amount, is_percentage=False)


def _read_total(document: Document, total: Total) -> None:
    number, symbol = total.money
    if not document.label_by_place(total.label, TOTAL):
        return
    _read_number(document, "total", total.amount, number)
    document.data.derive("currency_symbol", symbol)
    if total.currency:
        document.data.derive("currency", total.currency)
        return
    message = f'"{symbol}" does not say for certain which currency it is, so the currency is empty.'
    document.warn("ambiguous_currency", message, total.amount.page)


def _read_number(document: Document, name: str, amount: Text, number: Decimal) -> None:
    document.data.read(name, amount, convert=lambda _: number)


def _find_names(rows: Sequence[Row], total: Total, sums: Sums) -> Names:
    """Tells for each row which field it is, or nothing if that is not certain.

    An unknown label among known ones is something else than the fields. If all labels are unknown, the document is in
    another language. Then a row is certain if the amounts add up only when it is this one field, and do not add up when
    the row has another meaning. So a row with zero stays unknown.
    """
    choices = [row.choices for row in rows]
    known = tuple(map(_find_common, choices))
    # More unknown rows than fields cannot be resolved, and would take long.
    is_solvable = known.count(None) <= len(ORDER)
    if not is_solvable or not has_unknown_labels(rows, total):
        return known
    possible = product(*choices)
    fitting = [names for names in possible if _is_possible(rows, names, sums)]
    if not fitting:
        return known
    return tuple(map(_find_common, zip(*fitting, strict=True)))


def has_unknown_labels(rows: Sequence[Row], total: Total) -> bool:
    """Tells whether not a single label of the totals is known, as in a document in another language."""
    printed = [row.label for row in rows]
    printed.append(total.label)
    pairs = product(TOTAL_LABELS, printed)
    known = [text for label, text in pairs if label.resembles(text.text)]
    return not known


def _find_common(names: Names) -> str | None:
    """Returns the field if there is only one."""
    return names[0] if len(set(names)) == 1 else None


def _is_possible(rows: Sequence[Row], names: Names, sums: Sums) -> bool:
    places = [ORDER.index(name) for name in names if name]
    if places != sorted(set(places)):
        return False
    pairs = zip(names, rows, strict=True)
    amounts = {name: row.number for name, row in pairs if name}
    return not any(sums.find_mistakes(amounts))


def _find_decimals(rows: Sequence[Row], total: Total) -> int:
    """Finds the number of decimals to which the invoice rounds. Zeros at the end may be left out in print."""
    is_whole = total.currency in WHOLE_CURRENCIES or total.money.symbol in WHOLE_CURRENCIES
    numbers = [row.number for row in rows if not row.is_percentage]
    printed = map(count_decimals, (total.money.amount, *numbers))
    return max(0 if is_whole else USUAL_DECIMALS, *printed)


def _is_alone(side: Text, table: Table) -> bool:
    return len(side.cells) == 1 and table.is_at_the_end(side)
