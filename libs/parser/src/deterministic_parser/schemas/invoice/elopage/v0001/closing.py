"""Reads what is below the table: the total, the sums for each VAT rate, and notes about the VAT."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import CODES, can_stand_for, derive_currency
from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.amounts import parse_money, parse_rate
from deterministic_parser.schemas.invoice.elopage.v0001.items import keep_symbol
from deterministic_parser.schemas.invoice.elopage.v0001.totals import LABEL, NET, RATE, VAT

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.amounts import Money
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Block
    from deterministic_parser.schemas.invoice.elopage.v0001.items import Convert
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.elopage.v0001.rows import Cells
    from deterministic_parser.schemas.invoice.elopage.v0001.totals import Total, Totals

RATE_LABELS: Mapping[str, Label] = MappingProxyType(
    {RATE: labels.VAT_RATE, NET: labels.NET_SUM, VAT: labels.VAT_SUM},
)


def list_total_texts(totals: Totals, pages: Sequence[Text]) -> list[Text]:
    """Lists the texts at the places of the labels."""
    blocks = list(totals.header.values())
    if totals.sums:
        blocks.append(totals.sums[LABEL])
    return [totals.total.label, *(join_lines(pages, block) for block in blocks)]


def read_totals(reader: Reader, totals: Totals, paid: str) -> None:
    """Reads the totals and the notes. `paid` is the total on the payment page, as it is printed."""
    total = totals.total
    convert = keep_symbol(parse_money, total.money.symbol)
    if reader.claim(total.label, labels.TOTAL):
        reader.document.data.read("total", total.amount, convert=convert)
        _derive_currency(reader, total, parse_money(paid))
    _read_rates(reader, totals, convert)
    if totals.sums:
        _read_sums(reader, totals.sums, convert)
    reader.document.variable_text("vat_notes", *totals.notes)


def _derive_currency(reader: Reader, total: Total, paid: Money | None) -> None:
    """Stores the currency. The payment page has a code, which tells what a sign such as "$" means."""
    symbol = total.money.symbol
    is_same = paid is not None and paid.amount == total.money.amount
    if paid and is_same and paid.symbol in CODES and can_stand_for(symbol, paid.symbol):
        reader.document.data.derive("currency_symbol", symbol)
        reader.document.data.derive("currency", paid.symbol)
        return
    derive_currency(reader.document, symbol, total.amount.page)


def _read_rates(reader: Reader, totals: Totals, convert: Convert) -> None:
    pages = reader.document.pages
    are_known = []
    for name, block in totals.header.items():
        text = join_lines(pages, block)
        are_known.append(reader.claim(text, RATE_LABELS[name]))
    if not all(are_known):
        return
    for cells in totals.rates:
        row = reader.document.data.add_row("vat_rates")
        row.read(RATE, *cells[RATE].lines, convert=parse_rate)
        row.read(NET, *cells[NET].lines, convert=convert)
        row.read(VAT, *cells[VAT].lines, convert=convert)


def _read_sums(reader: Reader, sums: Cells, convert: Convert) -> None:
    label = join_lines(reader.document.pages, sums[LABEL])
    if reader.claim(label, labels.VAT_TOTAL):
        data = reader.document.data
        data.read("net_total", *sums[NET].lines, convert=convert)
        data.read("vat_total", *sums[VAT].lines, convert=convert)


def join_lines(pages: Sequence[Text], block: Block) -> Text:
    """Makes one text of the lines of a block."""
    return pages[block.page - 1].pick(block.lines)
