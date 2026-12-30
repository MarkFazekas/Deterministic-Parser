"""Understands the rows of the table, and reads those in which everything is as the layout prints it."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import codes
from deterministic_parser.schemas.invoice.alza.v0001.frame import (
    LEFT,
    LINE,
    are_following,
    are_texts_from,
    are_wrapped,
    is_text_to,
    measure,
)
from deterministic_parser.schemas.invoice.alza.v0001.labels import STATUS
from deterministic_parser.schemas.invoice.alza.v0001.sum_check import ItemNumbers
from deterministic_parser.schemas.invoice.alza.v0001.table import NAME_LEFT, NUMBER_COLUMNS, split_line

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.table import Cells

# The space for a line of a code and of a name.
CODE_WIDTH = 36.9
NAME_WIDTH = 158.4
CODE = rf"{codes.NOT_DATE}[^\W_](?:[\w.+/-]*[^\W_])?"
# A code breaks behind a hyphen, or anywhere if there is none.
NEXT_PART = "^[^-]+-?"
# The columns that can go on on the next lines.
TEXTS = frozenset(("code", "name"))
AMOUNTS = ("unit_price", "net", "vat", "gross")
WARRANTY = "warranty"
PARSE_WARRANTY = codes.convert(codes.WARRANTY)


class Item(NamedTuple):
    """A row with everything that it must have."""

    code: Lines
    name: Lines
    cells: Cells
    numbers: ItemNumbers

    @property
    def joined_code(self) -> str:
        """The whole code."""
        return "".join(part.text for part in self.code)


def understand(row: Lines) -> Item | None:
    """Understands a row, or nothing if a part is missing, stands at another place or is no number."""
    if not row:
        return None
    first, *others = map(split_line, row)
    numbers = _understand_numbers(first)
    has_more = any(other.keys() - TEXTS for other in others)
    if numbers is None or has_more or not are_following(row, LINE):
        return None
    code = _take_lines([first, *others], "code")
    name = _take_lines([first, *others], "name")
    item = Item(code, name, first, numbers)
    return item if _is_code(item) and _is_name(name) else None


def read_item(document: Document, item: Item) -> None:
    """Reads a row."""
    fields = document.data.add_row("items")
    fields.read("code", *item.code, convert=lambda _: item.joined_code)
    fields.read("name", *item.name)
    STATUS.warn_about_items(document, item.name)
    fields.read("quantity", item.cells["quantity"], convert=codes.parse_quantity)
    fields.read("vat_rate", item.cells["vat_rate"], convert=codes.parse_rate)
    for name in AMOUNTS:
        fields.read(name, item.cells[name], convert=codes.parse_amount)
    fields.read(WARRANTY, item.cells.get(WARRANTY), convert=PARSE_WARRANTY)


def _is_code(item: Item) -> bool:
    pairs = pairwise(item.code)
    is_wrapped = all(_has_no_space(before, after) for before, after in pairs)
    is_in_place = is_wrapped and are_texts_from(item.code, LEFT)
    return is_in_place and codes.fits(CODE, item.joined_code)


def _is_name(name: Lines) -> bool:
    return bool(name) and are_texts_from(name, NAME_LEFT) and are_wrapped(name, NAME_WIDTH)


def _are_in_columns(cells: Cells) -> bool:
    """Tells whether each number ends at the edge of its column."""
    for name, right in NUMBER_COLUMNS.items():
        cell = cells.get(name)
        if cell and not is_text_to(cell, right):
            return False
    return True


def _understand_numbers(cells: Cells) -> ItemNumbers | None:
    """Understands the numbers, if each ends at the edge of its column."""
    texts = {name: cell.text for name, cell in cells.items()}
    # Only the warranty can be missing.
    has_warranty = WARRANTY not in texts or PARSE_WARRANTY(texts[WARRANTY])
    if not has_warranty or not _are_in_columns(cells):
        return None
    quantity = codes.parse_quantity(texts.get("quantity", ""))
    rate = codes.parse_rate(texts.get("vat_rate", ""))
    printed = [texts.get(name, "") for name in AMOUNTS]
    amounts = codes.parse_all(codes.parse_amount, printed)
    if quantity is None or rate is None or not amounts:
        return None
    return ItemNumbers(quantity, rate, *amounts)


def _take_lines(lines: Sequence[Cells], column: str) -> Lines:
    """Takes the lines of a column, if none is missing between them."""
    parts = [line.get(column) for line in lines]
    found = [part for part in parts if part]
    return found if all(parts[: len(found)]) else ()


def _has_no_space(before: Text, after: Text) -> bool:
    """Tells whether a line of a code had no space for the next part, so that no two texts are joined."""
    part = after.search(NEXT_PART if before.text.endswith("-") else r"^\S")
    if part is None:
        return False
    return measure(before) + measure(part) > CODE_WIDTH
