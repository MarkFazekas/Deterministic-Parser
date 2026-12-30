"""Reads the items, whose numbers are already understood."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import warn_about_line
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import CLASSIFICATION, STATUS, has_label
from deterministic_parser.schemas.invoice.billsoft.v0001.values import leave_out_brackets, parse_exact, parse_rate
from deterministic_parser.schemas.unusual_numbers import warn_about_form, warn_about_quantity

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Fields, Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.billsoft.v0001.mistakes import Rate
    from deterministic_parser.schemas.invoice.billsoft.v0001.numbers_in_rows import Item
    from deterministic_parser.schemas.invoice.billsoft.v0001.table import Cells, Row
    from deterministic_parser.schemas.invoice.billsoft.v0001.values import Money

# Such as "(Goods / service: 00.14.63)" at the end of a description.
BRACKET = r"\([^():]+:\s[^()\s]*[0-9][^()\s]*\)$"
BRACKET_LABEL = r"(?<=\()[^():]+:"
# If the label is not known, only the form of a code tells what it is, here or in another item with the same label.
USUAL_CODE = "[0-9]{2}[.][0-9]{2}[.][0-9]{2}"
CERTAIN_CODE = rf"{USUAL_CODE}\)$"
# Such as "(Goods / service: 84 71)".
POSSIBLE_BRACKET = r"\([^():]+:\s[^()]*[0-9][^()]*\)$"


class Name(NamedTuple):
    """A description, and the classification at its end with its label, if it is certain."""

    words: Text
    label: Text | None = None
    code: Text | None = None


def split_names(pages: Sequence[Text], rows: Sequence[Row]) -> Sequence[Name]:
    """Splits each description before its last brackets, if they are a classification.

    They are one if their label is known, or if it stands before a certain code in any of the items.
    """
    printed = [_join_lines(pages, row.names) for row in rows]
    names = [_split_name(text) for text in printed]
    certain = {_join_words(name.label) for name in names if _is_certain(name)}
    split = []
    for name, text in zip(names, printed, strict=True):
        is_split = _join_words(name.label) in certain
        split.append(name if is_split else Name(text))
    return split


def _join_lines(pages: Sequence[Text], lines: Sequence[Text]) -> Text:
    page = pages[lines[0].page - 1]
    return page.pick(lines)


def _split_name(printed: Text) -> Name:
    bracket = printed.search(BRACKET)
    label = bracket.search(BRACKET_LABEL) if bracket else None
    if bracket is None or label is None or bracket == printed:
        return Name(printed)
    return Name(printed.leave_out(bracket), label, bracket.leave_out(label))


def _is_certain(name: Name) -> bool:
    if name.label is None or name.code is None:
        return False
    has_form = name.code.search(CERTAIN_CODE) is not None
    return has_form or CLASSIFICATION.is_known(name.label.text)


def _join_words(label: Text | None) -> str:
    """Returns a label without its line breaks."""
    words = label.text.split() if label else ()
    return " ".join(words)


def read_item(claims: Claims, item: Item, name: Name, money: Money) -> None:
    """Reads an item, unless its texts have a label of another part of the layout."""
    row = item.row
    cells = row.cells
    texts = (*row.names, *row.notes)
    if cells is None or any(map(has_label, texts)):
        return
    fields = claims.document.data.add_row("items")
    _read_texts(claims, fields, row, name)
    _read_quantity(claims, fields, item)
    fields.read("discount_rate", cells.discount, convert=parse_rate)
    fields.read("unit_price", cells.unit_price, convert=parse_exact)
    _read_amounts(fields, cells, item.numbers.rate, money)
    if not item.numbers.row.product:
        warn_about_quantity(claims.document, cells.unit_price)


def _read_quantity(claims: Claims, fields: Fields, item: Item) -> None:
    fields.read("quantity", item.quantity, convert=parse_exact)
    fields.read("unit", item.unit)
    if item.unit:
        STATUS.warn_about_sentences(claims.document, [item.unit])
    if not item.numbers.row.product:
        warn_about_quantity(claims.document, item.quantity)


def _read_amounts(fields: Fields, cells: Cells, rate: Rate, money: Money) -> None:
    fields.read("net", cells.net, convert=money.parse)
    read_rate(fields, cells.vat_rate, rate, ("vat_rate", "vat_code"))
    fields.read("vat", cells.vat, convert=money.parse)
    fields.read("gross", cells.gross, convert=money.parse_with_symbol)


def _read_texts(claims: Claims, fields: Fields, row: Row, name: Name) -> None:
    if name.label and claims.label(name.label, CLASSIFICATION):
        fields.read("name", name.words)
        _read_code(claims, fields, name.code)
    else:
        fields.read("name", *row.names)
        _warn_about_brackets(claims, row.names)
    STATUS.warn_about_items(claims.document, row.names)
    fields.read("note", *row.notes)
    STATUS.warn_about_sentences(claims.document, row.notes)
    for note in row.notes:
        if not STATUS.is_in_sentence(note.text):
            claims.warn_about_stamp(note)


def _read_code(claims: Claims, fields: Fields, code: Text | None) -> None:
    printed = fields.read("classification", code, convert=leave_out_brackets)
    if code and printed:
        warn_about_form(claims.document, code, "a classification", USUAL_CODE, printed)


def _warn_about_brackets(claims: Claims, lines: Sequence[Text]) -> None:
    """Warns about brackets at the end of a description that can be a classification, but do not have its form."""
    printed = _join_lines(claims.document.pages, lines)
    bracket = printed.search(POSSIBLE_BRACKET)
    label = bracket.search(BRACKET_LABEL) if bracket else None
    if bracket is None or label is None:
        return
    is_possible = claims.is_foreign or CLASSIFICATION.is_known(label.text)
    if is_possible or bracket.search(CERTAIN_CODE):
        warn_about_line(claims.document, bracket)


def read_rate(fields: Fields, printed: Text, rate: Rate, names: tuple[str, str]) -> None:
    """Reads a rate or a code into the field with its name."""
    rate_name, code_name = names
    if rate.code is None:
        fields.read(rate_name, printed, convert=parse_rate)
    else:
        fields.read(code_name, printed)
