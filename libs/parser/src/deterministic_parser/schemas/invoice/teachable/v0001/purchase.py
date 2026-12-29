"""Reads the rows of the table: the product, the discount, the subtotal, the tax and the total."""

from functools import partial
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.teachable.v0001.amounts import find_mistakes, parse_amount, parse_discount
from deterministic_parser.schemas.invoice.teachable.v0001.flow import flatten, join
from deterministic_parser.schemas.invoice.teachable.v0001.labels import DISCOUNT, PRODUCT_ID, SUBTOTAL, TAX, TOTAL
from deterministic_parser.schemas.money import parse_percentage

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.teachable.v0001.table import Row, Total

    Numbers = dict[str, Decimal | None]

DISCOUNT_ROW = "discount"
TAX_ROW = "tax"
# In the order in which they are printed; the discount can be missing.
ROWS: Mapping[str, Label] = MappingProxyType({DISCOUNT_ROW: DISCOUNT, "subtotal": SUBTOTAL, TAX_ROW: TAX})
HEADING = "Thanks for purchasing"
# The ID at the end of the name has no space, but it can be broken into several lines.
PRINTED_ID = r"\s*[^\s()]+(?:\n[^\s()]+)*"
ID_NUMBER = rf"(?<=\(ID:){PRINTED_ID}(?=\)$)"
ID_START = rf"\(ID:(?={PRINTED_ID}\)$)"
NAME = rf"^[\s\S]*?(?=\s*\(ID:{PRINTED_ID}\)$)"
# What stands in parentheses after a label.
INSIDE = r"(?<=\()[^()]+(?=\)$)"
START = r"^[^()]*\("
END = r"\)$"


class Product(NamedTuple):
    """The product, as far as it is printed."""

    name: Text | None = None
    label: Text | None = None
    number: Text | None = None


class LabelParts(NamedTuple):
    """A label, and what stands in parentheses after it."""

    label: Text
    inside: Text | None = None


def read_table(document: Document, rows: Sequence[Row], total: Total, heading: Sequence[Text]) -> None:
    """Reads the rows and the total, and warns if the amounts do not add up."""
    parse = partial(parse_amount, symbol=total.symbol, currency=total.currency)
    numbers: Numbers = {}
    first, *others = rows or (None,)
    if first and _read_product(document, first, heading):
        numbers["price"] = document.data.read("price", first.amount, convert=parse)
    waiting = list(ROWS)
    for row in others:
        parts = _split_label(join(document, row.label))
        name = _find_name(parts, waiting)
        if parts is None or name is None:
            numbers["unknown"] = None
            continue
        waiting = waiting[waiting.index(name) + 1 :]
        document.label(parts.label, ROWS[name])
        numbers |= _read_inside(document, name, parts.inside)
        numbers[name] = _read_row(document, name, row.amount, total)
    _read_total(document, total)
    numbers["total"] = document.data.read("total", total.amount, convert=parse)
    for mistake in find_mistakes(numbers):
        document.warn(*mistake)


def _find_name(parts: LabelParts | None, waiting: Sequence[str]) -> str | None:
    """Returns the field of a row, if its label is known and the row can come next."""
    if parts is None:
        return None
    wording = parts.label.text
    known = [name for name in waiting if ROWS[name].is_known(wording)]
    return known[0] if known else None


def _read_inside(document: Document, name: str, inside: Text | None) -> Numbers:
    """Reads what stands in the parentheses: the code of a discount, or the rate of a tax."""
    if name == DISCOUNT_ROW:
        document.data.read("discount_code", inside)
    if name != TAX_ROW:
        return {}
    return {"tax_rate": document.data.read("tax_rate", inside, convert=parse_percentage)}


def _read_row(document: Document, name: str, amount: Text, total: Total) -> Decimal | None:
    parse = parse_discount if name == DISCOUNT_ROW else parse_amount
    convert = partial(parse, symbol=total.symbol, currency=total.currency)
    return document.data.read(name, amount, convert=convert)


def _read_total(document: Document, total: Total) -> None:
    """Reads the label of the total, which has the currency."""
    parts = _split_label(total.label)
    if parts and document.label(parts.label, TOTAL):
        document.data.read("currency", parts.inside)
        document.data.derive("currency_symbol", total.symbol)


def _split_label(printed: Text | None) -> LabelParts | None:
    if printed is None:
        return None
    inside, start, end = map(printed.search, (INSIDE, START, END))
    if inside is None or start is None or end is None:
        return LabelParts(printed)
    return LabelParts(printed.pick((start, end)), inside)


def _read_product(document: Document, row: Row, heading: Sequence[Text]) -> bool:
    """Reads the name and the ID of the product, which can both be missing, and tells whether they are certain."""
    if not row.label:
        return not heading
    printed = join(document, row.label)
    product = _find_product(printed, heading) if printed else None
    if product is None:
        return False
    document.data.read("product", product.name)
    document.data.read("product_id", product.number)
    document.label(product.label, PRODUCT_ID)
    document.variable_text("heading", *heading)
    return True


def _find_product(printed: Text, heading: Sequence[Text]) -> Product | None:
    """Separates the name from the ID. The heading repeats the name; without a heading there is none."""
    shown = flatten(*heading)
    name = shown.removeprefix(flatten(HEADING))
    if heading and name == shown:
        return None
    if name == flatten(printed):
        return Product(printed)
    start, end, number = map(printed.search, (ID_START, END, ID_NUMBER))
    before = printed.search(NAME)
    is_same = name == flatten(before or "")
    if start is None or end is None or not is_same:
        return None
    return Product(before, printed.pick((start, end)), number)
