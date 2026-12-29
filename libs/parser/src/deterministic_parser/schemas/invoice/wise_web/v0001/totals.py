"""Reads the rows between the items and the total, and the total itself."""

from itertools import pairwise, product
from string import ascii_letters
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label, SchemaError
from deterministic_parser.schemas.currencies import WHOLE_CURRENCIES, derive_currency, find_currency
from deterministic_parser.schemas.invoice.wise_web.v0001.lines import take_lines
from deterministic_parser.schemas.money import (
    Money,
    parse_money,
    parse_number,
    parse_percentage,
)
from deterministic_parser.schemas.sums import Sums, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_web.v0001.table import Table
    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch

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
REQUIRED = ROWS.keys() - {"discount"}
MONEY_ROWS = ("subtotal", "discount", "tax", "shipping")
TOTAL_LABELS = (*ROWS.values(), TOTAL)
# Amounts with these signs can be whole numbers too.
WHOLE_SIGNS = frozenset(("¥", "₩"))
USUAL_DECIMALS = 2

# A label and an amount.
ROW_PARTS = 2
# In units of the font size: 56 mm for text of 10 points.
TOTALS_WIDTH = 15.9
EDGE_TOLERANCE = 0.5
NO_TOTAL = "The total is missing"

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


class Closing(NamedTuple):
    """The lines below the items, with the terms on the left and the totals on the right."""

    table: Table
    lines: Sequence[Text]
    # The left edge of the labels of the totals. The terms always end before it.
    edge: float

    def take_left_lines(self, lines: Iterable[Text]) -> list[Text]:
        """Takes what is left of the totals, such as the terms, from the lines that have a text of the layout there."""
        left = self.table.header.left
        return [taken for line in lines for taken in take_lines(line, left, self.edge)]

    @property
    def cells(self) -> list[Text]:
        """All texts, among which are the labels."""
        return [cell for line in self.lines for cell in line.cells]

    def take_right_side(self, line: Text) -> Text:
        """Returns the part of a line that belongs to the totals."""
        return line.take_column(left=self.edge)


def split_lines(table: Table, lines: Sequence[Text]) -> tuple[Sequence[Text], Closing]:
    """Separates the lines of the items from those below them, which start with the first row of the totals."""
    for index, line in enumerate(lines):
        label = _find_first_label(table, line)
        if label:
            closing = Closing(table, lines[index:], label.left)
            return lines[:index], closing
    raise SchemaError(NO_TOTAL)


def _find_first_label(table: Table, line: Text) -> Text | None:
    """Finds the label in the first row of the totals: beside it stands an amount with a currency.

    The totals are as wide as this however narrow or wide the page is, or wider if an amount needs it. The columns of
    the table change with the page, so a label can start left or right of the end of the unit costs.
    """
    usual_edge = table.header.right - (TOTALS_WIDTH + EDGE_TOLERANCE) * table.size
    cells = line.take_column(left=min(usual_edge, table.unit_cost.right)).cells
    if len(cells) != ROW_PARTS:
        return None
    label, amount = cells
    is_item = parse_number(label.text) is not None
    return None if is_item or parse_money(amount.text) is None else label


def find_total(closing: Closing) -> Total:
    """Finds the total: an amount alone on its line, below a label that is also alone. Both end where the table ends."""
    table = closing.table
    sides = enumerate(map(closing.take_right_side, closing.lines))
    filled = [(index, side) for index, side in sides if side]
    for (_, label), (index, amount) in pairwise(filled):
        money = parse_money(amount.text)
        if money and _is_alone(label, table) and _is_alone(amount, table):
            return Total(index, label, amount, money)
    raise SchemaError(NO_TOTAL)


def read_totals(
    document: Document, closing: Closing, total: Total, items: Sequence[ItemAmounts], *, is_foreign: bool
) -> None:
    """Reads the rows and the total, and warns if the amounts do not add up."""
    rows = _find_rows(closing, total)
    sums = Sums(items, total.money.amount, _find_decimals(rows, total))
    amounts: dict[str, Decimal] = {}
    names = _find_names(rows, sums, is_foreign=is_foreign)
    for row, name in zip(rows, names, strict=True):
        if name is None or name in amounts:
            continue
        if document.label_by_place(row.label, ROWS[name]):
            amounts[name] = row.number
            _read_number(document, name, row.amount, row.number)
    mistakes = list(sums.find_mistakes(amounts))
    # An unknown label can also be that of another amount, such as a deposit.
    has_total = not mistakes or TOTAL.is_known(total.label.text)
    if has_total:
        _read_total(document, total)
    are_read = has_total and _are_read(closing, total, amounts)
    _warn(document, sums, mistakes, are_read=are_read)


def _warn(document: Document, sums: Sums, mistakes: Iterable[Mismatch], *, are_read: bool) -> None:
    for item_mistake in sums.find_item_mistakes():
        document.warn(*item_mistake)
    # An amount that is not read is no zero, so nothing is said about the sums then.
    if are_read and sums.are_items_read:
        for mistake in mistakes:
            document.warn(*mistake)


def _are_read(closing: Closing, total: Total, amounts: Mapping[str, Decimal]) -> bool:
    """Tells whether all rows above the total are read, and none is missing but the discount."""
    sides = map(closing.take_right_side, closing.lines[: total.line_count])
    # The label of the total is one of them.
    *printed, _ = filter(None, sides)
    is_missing = REQUIRED - amounts.keys()
    return len(printed) == len(amounts) and not is_missing


def _find_rows(closing: Closing, total: Total) -> list[Row]:
    """Finds the rows above the total whose amounts are understood."""
    sides = map(closing.take_right_side, closing.lines[: total.line_count])
    rows = (_understand(side.cells, total.money.symbol) for side in sides)
    return list(filter(None, rows))


def _understand(cells: Sequence[Text], symbol: str) -> Row | None:
    """Understands a row, unless its symbol does not fit that of the total."""
    if len(cells) != ROW_PARTS:
        return None
    label, amount = cells
    if not label.is_single or not amount.is_single:
        return None
    percentage = parse_percentage(amount.text)
    if percentage is not None:
        return Row(label, amount, percentage, is_percentage=True)
    money = parse_money(amount.text)
    if money is None or not _is_same_symbol(money.symbol, symbol):
        return None
    return Row(label, amount, money.amount, is_percentage=False)


def _is_same_symbol(printed: str, symbol: str) -> bool:
    """Tells whether a row has the symbol of the total, or its short form without the letters, as "$" for "US$".

    With anything else, such as "No$", another text touches the amount, and it would be lost without a word.
    """
    is_short_form = printed == symbol.lstrip(ascii_letters) and not printed.isalpha()
    return printed == symbol or is_short_form


def _read_total(document: Document, total: Total) -> None:
    number, symbol = total.money
    if not document.label_by_place(total.label, TOTAL):
        return
    _read_number(document, "total", total.amount, number)
    derive_currency(document, symbol, total.amount.page)


def _read_number(document: Document, name: str, amount: Text, number: Decimal) -> None:
    document.data.read(name, amount, convert=lambda _: number)


def _find_names(rows: Sequence[Row], sums: Sums, *, is_foreign: bool) -> Names:
    """Tells for each row which field it is, or nothing if that is not certain.

    An unknown label is something else than the fields, unless the document is in another language. Then a row is
    certain if the amounts add up only when it is this one field, and do not add up when the row has another meaning. So
    a row with zero stays unknown.
    """
    choices = [row.choices for row in rows]
    known = tuple(map(_find_common, choices))
    # More unknown rows than fields cannot be resolved, and would take long.
    is_solvable = known.count(None) <= len(ORDER)
    if not is_solvable or not is_foreign:
        return known
    possible = product(*choices)
    fitting = [names for names in possible if _is_possible(rows, names, sums)]
    if not fitting:
        return known
    return tuple(map(_find_common, zip(*fitting, strict=True)))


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
    is_whole = total.currency in WHOLE_CURRENCIES or total.money.symbol in WHOLE_SIGNS
    numbers = [row.number for row in rows if not row.is_percentage]
    printed = map(count_decimals, (total.money.amount, *numbers))
    return max(0 if is_whole else USUAL_DECIMALS, *printed)


def _is_alone(side: Text, table: Table) -> bool:
    return side.is_single and table.is_at_the_end(side)
