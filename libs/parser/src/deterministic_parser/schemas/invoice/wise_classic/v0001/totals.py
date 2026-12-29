"""Reads the rows between the items and the total, and the total itself."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.money import parse_percentage
from deterministic_parser.schemas.sums import Sums

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.amounts import Style
    from deterministic_parser.schemas.invoice.wise_classic.v0001.rows import Closing, Total
    from deterministic_parser.schemas.sums import ItemAmounts, Mismatch

DISCOUNT = "discount"
TAX_RATE = "tax_rate"
# In the order in which they are printed. Only the discount disappears when it is empty.
ROWS: Mapping[str, Label] = MappingProxyType(
    {
        "subtotal": Label("subtotal", "SUBTOTAL"),
        DISCOUNT: Label("discount", "DISCOUNT"),
        TAX_RATE: Label("tax rate", "(TAX RATE)"),
        "tax": Label("tax", "TAX"),
    }
)
REQUIRED = ROWS.keys() - {DISCOUNT}
TOTAL = Label("total", "INVOICE TOTAL")
TOTAL_LABELS = (*ROWS.values(), TOTAL)


def read_totals(
    document: Document,
    closing: Closing,
    items: Sequence[ItemAmounts],
    *,
    is_foreign: bool,
) -> None:
    """Reads the rows and the total, and warns if the amounts do not add up."""
    total = closing.total
    names = _guess_names(closing) if is_foreign else _find_names(closing)
    amounts = _understand(closing, names)
    sums = Sums(items, total.money.amount, closing.style.decimals)
    mistakes = list(sums.find_mistakes(amounts))
    are_sums_right = not mistakes and not any(sums.find_item_mistakes())
    is_certain = are_sums_right and len(amounts) == len(closing.rows)
    # Without known labels, only the sum says for certain what the amounts are.
    if is_foreign and not is_certain:
        return
    _read_rows(document, closing, names, amounts)
    # The same holds for a total in two lines.
    has_label = is_foreign or TOTAL.is_known(total.label.text)
    has_total = has_label and (is_certain or len(total.lines) == 1)
    if has_total:
        _read_total(document, total)
    _warn(document, sums, mistakes, are_read=has_total and _are_read(closing, amounts))


def _warn(document: Document, sums: Sums, mistakes: Iterable[Mismatch], *, are_read: bool) -> None:
    for item_mistake in sums.find_item_mistakes():
        document.warn(*item_mistake)
    # An amount that is not read is no zero, so nothing is said about the sums then.
    if are_read and sums.are_items_read:
        for mistake in mistakes:
            document.warn(*mistake)


def _are_read(closing: Closing, amounts: Mapping[str, Decimal]) -> bool:
    """Tells whether all rows are read, and none is missing but the discount."""
    is_missing = REQUIRED - amounts.keys()
    return len(amounts) == len(closing.rows) and not is_missing


def _find_names(closing: Closing) -> list[str]:
    """Returns the field of each row, or an empty name if its label is not known."""
    names = []
    for row in closing.rows:
        wording = row.label.text
        known = [name for name in ROWS if ROWS[name].is_known(wording)]
        names.append(known[0] if known else "")
    return names


def _guess_names(closing: Closing) -> list[str]:
    """Returns the fields of the rows in a document in another language, if it has exactly those of the layout."""
    count = len(closing.rows)
    names = list(ROWS)
    if count < len(names):
        names.remove(DISCOUNT)
    return names if len(names) == count else ["" for _ in closing.rows]


def _understand(closing: Closing, names: Sequence[str]) -> dict[str, Decimal]:
    """Understands the amounts of the known rows, or none if they are not in the order of the layout."""
    order = tuple(ROWS)
    places = [order.index(name) for name in names if name]
    if places != sorted(set(places)):
        return {}
    amounts = {}
    for name, row in zip(names, closing.rows, strict=True):
        number = _parse(name, row.amount.text, closing.style)
        if name and number is not None:
            amounts[name] = number
    return amounts


def _parse(name: str, text: str, style: Style) -> Decimal | None:
    if name == TAX_RATE:
        rate = parse_percentage(text)
        return None if rate is None or rate < 0 else rate
    amount = style.parse_amount(text)
    # The layout prints a discount as a negative amount, so a missing sign means that something is lost.
    is_wrong = name == DISCOUNT and amount is not None and amount > 0
    return None if is_wrong else amount


def _read_rows(
    document: Document,
    closing: Closing,
    names: Sequence[str],
    amounts: Mapping[str, Decimal],
) -> None:
    for name, row in zip(names, closing.rows, strict=True):
        number = amounts.get(name)
        if number is not None:
            document.label_by_place(row.label, ROWS[name])
            _read_number(document, name, [row.amount], number)


def _read_total(document: Document, total: Total) -> None:
    document.label_by_place(total.label, TOTAL)
    _read_number(document, "total", total.lines, total.money.amount)
    derive_currency(document, total.money.symbol, total.label.page)


def _read_number(
    document: Document,
    name: str,
    lines: Sequence[Text],
    number: Decimal,
) -> None:
    document.data.read(name, *lines, convert=lambda _: number)
