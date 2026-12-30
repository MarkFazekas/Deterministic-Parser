"""Reads the summary of the VAT rates."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.places import make_columns
from deterministic_parser.schemas.invoice.yettel.v0001.records import RateRecord, TaxGroup
from deterministic_parser.schemas.invoice.yettel.v0001.rows import make_header, missing
from deterministic_parser.schemas.invoice.yettel.v0001.values import (
    parse_amount,
    parse_classification,
    parse_rate,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Fields
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.places import Cells
    from deterministic_parser.schemas.invoice.yettel.v0001.records import Bill
    from deterministic_parser.schemas.invoice.yettel.v0001.rows import Rows

TEXT_END = 225
# A little to the right of the other tables, because a rate with one digit stands further there.
RATE_LEFT = 40.5
HEADER = make_header(
    1,
    {TEXT_END: labels.TAX_RATE},
    {430: labels.VAT_BASE, 600: labels.VAT},
)
COLUMNS = make_columns(
    {"text": (TEXT_END, RATE_LEFT), "classification": (350, 232.8)},
    {"net": (430, 424.6), "vat": (600, 570)},
)


def read_rates(rows: Rows, bill: Bill) -> list[RateRecord]:
    """Reads the rows of the rates and the total, which is that of the first page."""
    rows.claims.require(rows.take(), labels.TELECOM_RATES)
    rows.take_header(HEADER)
    rates = []
    cells = rows.take_cells(COLUMNS, HEADER)
    while cells["classification"]:
        rates.append(_read_rate(rows, cells))
        cells = rows.take_cells(COLUMNS, HEADER)
    rows.claims.require(cells["text"], labels.TOTAL)
    amounts = (cells["net"], cells["vat"])
    printed = [parse_amount(amount.text) for amount in amounts]
    if not rates or printed != [bill.amounts.net, bill.amounts.vat]:
        raise missing(cells.values())
    for amount in amounts:
        rows.claims.repeat(amount, amount.text)
    return rates


def _read_rate(rows: Rows, cells: Cells) -> RateRecord:
    fields = rows.claims.document.data.add_row("vat_rates")
    tax = _read_tax(rows.claims, fields, cells)
    net = fields.read("net", cells["net"], convert=parse_amount)
    vat = fields.read("vat", cells["vat"], convert=parse_amount)
    if tax is None or net is None or vat is None:
        raise missing(cells.values())
    return RateRecord(cells["text"], tax, net, vat)


def _read_tax(claims: Claims, fields: Fields, cells: Cells) -> TaxGroup | None:
    """Reads a rate such as "20% VAT rate" and its classification."""
    printed = cells["text"].search("^[0-9,]+(?=%)")
    rate = fields.read("rate", printed, convert=parse_rate)
    classification = fields.read("classification", cells["classification"], convert=parse_classification)
    if printed is None or rate is None or classification is None:
        return None
    name = cells["text"].leave_out(printed)
    sign = name.search("^%")
    if sign:
        claims.repeat(sign, "%")
        claims.require(name.leave_out(sign), labels.RATE_NAME)
    return TaxGroup(rate, classification)
