"""Reads the table and everything below it, and checks whether the amounts add up."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import count_usual_decimals
from deterministic_parser.schemas.invoice.thrivecart.v0001.amounts import find_mistakes
from deterministic_parser.schemas.invoice.thrivecart.v0001.closing import read_closing
from deterministic_parser.schemas.invoice.thrivecart.v0001.items import read_items
from deterministic_parser.schemas.invoice.thrivecart.v0001.rows import find_rows
from deterministic_parser.schemas.invoice.thrivecart.v0001.totals import find_totals, read_totals

if TYPE_CHECKING:
    from deterministic_parser.schema import Document
    from deterministic_parser.schemas.invoice.thrivecart.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.thrivecart.v0001.header import Headline
    from deterministic_parser.schemas.invoice.thrivecart.v0001.table import Table


def read_table(document: Document, frame: Frame, table: Table, headline: Headline) -> None:
    """Reads the items, and everything below them."""
    rows, rest = find_rows(frame, table.headers, table.lines)
    paid_now = read_items(document, rows, headline.currency)
    found = find_totals(frame, table.headers[0], rows, rest)
    amounts = read_totals(document, found, headline.currency)
    if "total" not in amounts:
        return
    lines = rest[len(found) :]
    read_closing(document, frame, found[-1].label, lines)
    amounts["headline_total"] = headline.total
    decimals = count_usual_decimals(headline.currency.code)
    for mistake in find_mistakes(paid_now, amounts, decimals):
        document.warn("amounts_do_not_add_up", mistake)
