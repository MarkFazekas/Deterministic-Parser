"""Reads the items and the last rows of the table."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.invoice.libristo.v0001.codes import warn_about_code
from deterministic_parser.schemas.invoice.libristo.v0001.labels import (
    AMOUNT,
    DESCRIPTION,
    QUANTITY,
    SHIPPING,
    STATUS,
    VAT_RATE,
    has_clear_label,
)
from deterministic_parser.schemas.invoice.libristo.v0001.values import parse_quantity, parse_vat_rate

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.libristo.v0001.amounts import Amounts
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.libristo.v0001.find_table import Cells, Row, Rows
    from deterministic_parser.schemas.invoice.libristo.v0001.last_rows import LastRow
    from deterministic_parser.schemas.invoice.libristo.v0001.values import Money

COLUMNS = (DESCRIPTION, QUANTITY, VAT_RATE, AMOUNT, AMOUNT)


def read_rows(claims: Claims, rows: Rows, amounts: Amounts) -> None:
    """Reads the items and the last rows, if the labels of all columns are known."""
    are_headers_known = [claims.label_all(header, COLUMNS) for header in rows.headers]
    if all(are_headers_known):
        for row in amounts.items:
            _read_item(claims, row, amounts.total)
        for last in amounts.last_rows:
            _read_last_row(claims, last, amounts.total)


def _read_item(claims: Claims, row: Row, total: Money) -> None:
    """Reads an item, unless its description has a label of another part of the layout."""
    document = claims.document
    if any(map(has_clear_label, row.names)):
        return
    fields = document.data.add_row("items")
    fields.read("name", *row.names)
    STATUS.warn_about_items(document, row.names)
    fields.read("code", row.code)
    warn_about_code(document, row)
    fields.read("quantity", row.cells.quantity, convert=parse_quantity)
    fields.read("vat_rate", row.cells.rate, convert=parse_vat_rate)
    fields.read("amount", row.cells.amount, convert=total.parse_same)
    claims.fix(row.cells.first_amount)
    claims.found["items"] = row.cells.amount.text


def _read_last_row(claims: Claims, last: LastRow, total: Money) -> None:
    if last.carrier and has_clear_label(last.carrier):
        return
    if not claims.label(last.printed, last.label):
        return
    # The role of the label is the name of the field.
    cells = last.row.cells
    claims.read(last.label.role, cells.amount, convert=total.parse_same)
    _fix_numbers(claims, cells)
    if last.label == SHIPPING and last.carrier:
        claims.fix(last.dash)
        claims.read("carrier", last.carrier)
        warn_about_labels(claims.document, [last.carrier])
        STATUS.warn_about_sentences(claims.document, [last.carrier])


def _fix_numbers(claims: Claims, cells: Cells) -> None:
    """Claims the numbers that are the same in every such row, and the amount that is there twice."""
    claims.fix(cells.quantity, cells.rate, cells.first_amount)
