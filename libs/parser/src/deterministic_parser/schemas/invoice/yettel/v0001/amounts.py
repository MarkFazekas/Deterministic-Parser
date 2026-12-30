"""Reads the amounts of the first page."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import find_currency
from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.claims import unexpected
from deterministic_parser.schemas.invoice.yettel.v0001.places import LEFT, make_columns, starts_at
from deterministic_parser.schemas.invoice.yettel.v0001.records import Amounts, Bill
from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows, make_header, missing, read_all
from deterministic_parser.schemas.invoice.yettel.v0001.values import parse_grouped

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Fields, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.frame import Band
    from deterministic_parser.schemas.invoice.yettel.v0001.places import Cells
    from deterministic_parser.schemas.invoice.yettel.v0001.rows import ParseAmount

TOP = 284
BOTTOM = 382
# The QR code stands on the right.
RIGHT = 485
TEXT_END = 240
INDENTED = 73.8
HEADER = make_header(
    1,
    {TEXT_END: labels.FEES},
    {320: labels.NET, 400: labels.VAT, RIGHT: labels.TOTAL},
)
COLUMNS = make_columns(
    {"text": (TEXT_END, LEFT)},
    {"net": (320, 309), "vat": (400, 390.9), "gross": (RIGHT, 472.7)},
)
TEXT, *AMOUNT_COLUMNS = COLUMNS
INDENTED_COLUMNS = (TEXT.move(INDENTED), *AMOUNT_COLUMNS)


def find_table(page: Text) -> Text:
    """Finds the table on the first page."""
    return page.within(top=TOP, bottom=BOTTOM, right=RIGHT)


def list_row_labels(page: Text) -> Iterator[Text]:
    """Lists the texts on the left, which are labels but for a change of the amount to pay."""
    for line in find_table(page).lines:
        text = line.within(right=TEXT_END)
        if text and not text.search("[0-9]"):
            yield text


def read_total(claims: Claims, band: Band) -> None:
    """Reads the large amount to pay with its currency."""
    symbol = band.amount.search(r"\S+$")
    if symbol and claims.label(band.label, labels.TO_PAY):
        number = band.amount.leave_out(symbol)
        claims.document.data.read("total", number, convert=parse_grouped)
        claims.document.data.read("currency_symbol", symbol)
        currency = find_currency(symbol.text)
        if currency:
            claims.document.data.derive("currency", currency)


def read_fees(claims: Claims, to_pay: Decimal) -> Bill:
    """Reads the table from top to bottom. Its rows are always the same, but for the changes of the amount to pay."""
    rows = Rows(claims, [find_table(claims.document.pages[0])])
    fields = claims.document.data
    rows.take_header(HEADER)
    claims.require(rows.take(), labels.SIM_FEES)
    telecom = rows.take_labelled(INDENTED_COLUMNS, labels.TELECOM_FEES)
    total = rows.take_labelled(COLUMNS, labels.TOTAL)
    amounts = read_all(fields, total, "{}_total", parse_grouped)
    # Other services would have a row of their own, which the schema does not know.
    for name in Amounts._fields:
        claims.require_repeated(telecom[name], total[name].text)
    claims.require(rows.take(), labels.CHANGES)
    changes = _read_changes(rows)
    payable = _read_payable(rows, to_pay)
    rows.finish()
    return Bill(to_pay, amounts, changes, payable)


def _read_payable(rows: Rows, to_pay: Decimal) -> Amounts:
    """Reads the last row. The large amount above the table says the same as its last column."""
    cells = rows.take_labelled(COLUMNS, labels.TO_PAY)
    fields = rows.claims.document.data
    net = fields.read("payable_net", cells["net"], convert=parse_grouped)
    vat = fields.read("payable_vat", cells["vat"], convert=parse_grouped)
    gross = cells["gross"]
    is_same = parse_grouped(gross.text) == to_pay
    if net is None or vat is None or not is_same:
        raise missing(cells.values())
    rows.claims.repeat(gross, gross.text)
    return Amounts(net, vat, to_pay)


def _read_changes(rows: Rows) -> Sequence[Amounts]:
    """Reads what changes the amount to pay, or the sentence that nothing does."""
    line = rows.upcoming
    if line and starts_at(line, INDENTED):
        rows.claims.require(rows.take(), labels.NO_CHANGE)
        return ()
    fields = rows.claims.document.data
    changes = []
    while rows.upcoming and not _is_last(rows.upcoming):
        cells = rows.take_cells(COLUMNS)
        changes.append(read_change(rows.claims, fields, cells, parse_grouped))
    if not changes:
        raise unexpected(rows.take())
    return changes


def read_change(claims: Claims, fields: Fields, cells: Cells, convert: ParseAmount) -> Amounts:
    """Reads a change of the amount to pay. Only an advance that is used up is known, which makes it smaller."""
    amounts = [cells[name].text for name in Amounts._fields]
    is_negative = all(amount.startswith("-") for amount in amounts)
    if not cells["text"] or not is_negative:
        raise missing(cells.values())
    change = fields.add_row("changes")
    claims.texts.free(change, "description", cells["text"])
    return read_all(change, cells, "{}", convert)


def _is_last(line: Text) -> bool:
    """Tells whether this is the row below the changes, whose amounts are not negative."""
    amounts = line.within(left=TEXT_END).cells
    return not any(amount.text.startswith("-") for amount in amounts)
