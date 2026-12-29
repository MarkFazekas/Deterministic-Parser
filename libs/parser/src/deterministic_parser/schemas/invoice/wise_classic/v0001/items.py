"""Reads the header of the table and the items that were found."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.wise_classic.v0001.table import AMOUNT, NUMBERS, QUANTITY, UNIT_COST
from deterministic_parser.schemas.invoice.wise_classic.v0001.words import join_lines
from deterministic_parser.schemas.money import parse_number
from deterministic_parser.schemas.sums import ItemAmounts

if TYPE_CHECKING:
    from collections.abc import Iterable
    from decimal import Decimal

    from deterministic_parser.schema import Document, Fields
    from deterministic_parser.schemas.invoice.wise_classic.v0001.amounts import Style
    from deterministic_parser.schemas.invoice.wise_classic.v0001.header import Header
    from deterministic_parser.schemas.invoice.wise_classic.v0001.runs import Run
    from deterministic_parser.schemas.invoice.wise_classic.v0001.table import Item

COLUMNS = (
    Label("description", "DESCRIPTION"),
    Label("unit cost", "UNIT COST"),
    Label("quantity", "QTY/HR RATE"),
    Label("amount", "AMOUNT"),
)
# The amounts of an item that is not read.
NOT_READ = ItemAmounts(None, None, None)


def read_columns(document: Document, header: Header) -> bool:
    """Reads the labels of the columns, and tells whether each of them is at its place."""
    is_accepted = []
    texts = zip(header.labels, header.ends, strict=True)
    for (whole, end), label in zip(texts, COLUMNS, strict=True):
        # If the last line alone is a known label, the text above it is something else.
        printed = end if label.is_known(end.text) else whole
        is_accepted.append(document.label_by_place(printed, label))
    return all(is_accepted)


def read_items(document: Document, found: Iterable[Item], style: Style) -> list[ItemAmounts]:
    """Reads the items."""
    return [_read_item(document, item, style) for item in found]


def _read_item(document: Document, item: Item, style: Style) -> ItemAmounts:
    row = document.data.add_row("items")
    row.read("description", *item.description)
    amounts = _understand(item, style)
    runs = item.numbers.values()
    most_lines = max(len(run.lines) for run in runs)
    # Two lines are only certainly one number if the item adds up with it.
    if most_lines > 1 and not amounts.is_product(style.decimals):
        return NOT_READ
    for name, number in zip(NUMBERS, amounts, strict=True):
        run = item.numbers.get(name)
        if run:
            _read_number(row, name, run, number)
    return amounts


def _understand(item: Item, style: Style) -> ItemAmounts:
    """Understands the numbers."""
    numbers = item.numbers.items()
    texts = {name: join_lines(run.lines) for name, run in numbers}
    return ItemAmounts(
        style.parse_price(texts.get(UNIT_COST, "")),
        parse_number(texts.get(QUANTITY, "")),
        style.parse_amount(texts.get(AMOUNT, "")),
    )


def _read_number(
    row: Fields,
    name: str,
    run: Run,
    number: Decimal | None,
) -> None:
    row.read(name, *run.lines, convert=lambda _: number)
