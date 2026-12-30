"""Reads the items, the totals and the post offices, if their labels are the right ones."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.postal_services.v0001 import items, labels, totals
from deterministic_parser.schemas.invoice.postal_services.v0001.amounts import (
    NUMBER_OF_UNITS,
    understand_details,
    understand_item,
    understand_office,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.headers import claim_header
from deterministic_parser.schemas.invoice.postal_services.v0001.office_rows import (
    AGREEMENT,
    DAY,
    NAME,
    NET,
    OWN_CODE,
    OWN_NAME,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.values import (
    AMBIGUOUS,
    DIGITS,
    make_amount_parser,
    parse_code,
    parse_date,
    parse_document_number,
    parse_number,
    parse_rate,
    parse_whole,
    parse_words,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Fields, Label, Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.body import Body
    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.postal_services.v0001.offices import (
        DetailRow,
        DetailTable,
        OfficeRow,
        OfficeTable,
    )

    type Labels = Mapping[str, Label]

FIRST_LABELS: Labels = MappingProxyType(
    {
        items.TARIFF: labels.TARIFF,
        "article_number": labels.ARTICLE,
        "description": labels.DESCRIPTION,
        items.RATE: labels.VAT_RATE,
    }
)
SECOND_LABELS: Labels = MappingProxyType(
    {
        items.UNIT: labels.UNIT,
        "quantity": labels.QUANTITY,
        "unit_price": labels.UNIT_PRICE,
        "net": labels.NET,
        "discount": labels.DISCOUNT,
        "surcharge": labels.SURCHARGE,
        "vat_base": labels.VAT_BASE,
        "vat": labels.VAT,
        "gross": labels.GROSS,
    }
)
TOTAL_LABELS: Labels = MappingProxyType(
    {
        totals.NAME: labels.VAT_RATE,
        "net": labels.RATE_NET,
        "discount": labels.RATE_DISCOUNT,
        "surcharge": labels.RATE_SURCHARGE,
        totals.BASE: labels.RATE_BASE,
        totals.VAT: labels.RATE_VAT,
        "gross": labels.TOTAL,
    }
)
# The headers of these two columns can touch, so that they are one text.
JOINED_TOTAL_LABELS: Labels = MappingProxyType(
    {
        totals.NAME: labels.VAT_RATE,
        "net": labels.RATE_NET,
        "discount": labels.RATE_DISCOUNT,
        "surcharge": labels.RATE_SURCHARGE,
        totals.VAT: labels.RATE_BASE_AND_VAT,
        "gross": labels.TOTAL,
    }
)
OFFICE_LABELS: Labels = MappingProxyType(
    {
        AGREEMENT: labels.OFFICE_AGREEMENT,
        NAME: labels.OFFICE,
        "period_start": labels.PERIOD_START,
        "period_end": labels.PERIOD_END,
        NET: labels.OFFICE_NET,
        "gross": labels.GROSS,
        "reduced_net": labels.REDUCED_NET,
        "reduced_gross": labels.REDUCED_GROSS,
    }
)
DAY_LABELS: Labels = MappingProxyType(
    {
        AGREEMENT: labels.OFFICE_AGREEMENT,
        NAME: labels.OFFICE,
        OWN_CODE: labels.OWN_CODE,
        OWN_NAME: labels.OWN_NAME,
        DAY: labels.DAY,
        NET: labels.DAY_NET,
    }
)


def read_items(claims: Claims, body: Body) -> None:
    """Reads the header, the rule below it and the items."""
    table = body.table
    is_known = claim_header(claims, table.header, FIRST_LABELS)
    is_known = claim_header(claims, table.second_header, SECOND_LABELS) and is_known
    if not is_known:
        return
    for rule in table.rules:
        claims.document.fixed_text(rule, rule.text)
    for item in body.items.rows:
        if understand_item(item, body.decimals):
            _read_item(claims, item, body.decimals)
            _check_item(claims, item)
            claims.found["items"] = "read"


def _read_item(claims: Claims, item: items.RawItem, decimals: int) -> None:
    fields = claims.document.data.add_row("items")
    fields.read("article_number", *item.article, convert=parse_code)
    fields.read("description", *item.description)
    fields.read("unit", *item.unit, convert=parse_words)
    fields.read(items.RATE, item.rate, convert=parse_rate)
    for name, number in item.numbers.items():
        is_amount = name in totals.AMOUNT_COLUMNS
        fields.read(name, number, convert=make_amount_parser(decimals) if is_amount else parse_number)
    if item.price_line:
        _read_price_line(claims, fields, item.price_line)


def _read_price_line(claims: Claims, fields: Fields, line: Text) -> None:
    """Reads for how many units the price is. The unit is that of the item, but another currency stays a leftover."""
    number = line.search(NUMBER_OF_UNITS)
    fields.read("price_quantity", number, convert=parse_whole)
    currency = line.search("^[A-Z]{3}/")
    if number is None or currency is None:
        return
    others = [line.leave_out(currency).leave_out(number)]
    if currency.text == f"{claims.found.get('currency')}/":
        others.append(currency)
    for part in filter(None, others):
        claims.document.fixed_text(part, part.text)


def _check_item(claims: Claims, item: items.RawItem) -> None:
    labels.STATUS.warn_about_items(claims.document, item.description)
    labels.STATUS.warn_about_sentences(claims.document, item.unit)
    _check_quantity(claims, item)
    _check_article(claims, item)


def _check_article(claims: Claims, item: items.RawItem) -> None:
    """Warns about an item without one of its texts, and about an article number with a letter."""
    texts = {"article number": item.article, "description": item.description, "unit": item.unit}
    missing = [name for name, lines in texts.items() if not lines]
    if missing:
        message = f"An item has no {' and no '.join(missing)}, although the layout always has them."
        claims.document.warn("part_missing", message, item.rate)
    if item.article:
        printed = "".join(line.text for line in item.article)
        warn_about_form(claims.document, item.article[0], "article number", DIGITS, printed)


def _check_quantity(claims: Claims, item: items.RawItem) -> None:
    """Warns about a quantity that no amount proves, if it could be a thousand times as much, or as little."""
    quantity = item.numbers["quantity"]
    net = parse_number(item.numbers["net"].text)
    if not net and AMBIGUOUS.fullmatch(quantity.text):
        message = (
            f'"{quantity.text}" is read with a decimal comma. The amount of the item is zero, so it proves nothing.'
        )
        claims.document.warn("ambiguous_number", message, quantity)


def read_totals(claims: Claims, found: totals.Totals, decimals: int) -> None:
    """Reads the rows of the rates, their total and the grand total."""
    parse = make_amount_parser(decimals)
    if not found.grand_total or not _claim_total_header(claims, found):
        return
    for cells in found.rates:
        fields = claims.document.data.add_row("vat_rates")
        fields.read("rate", cells[totals.NAME], convert=parse_rate)
        for name in totals.AMOUNT_COLUMNS:
            fields.read(name, cells[name], convert=parse)
    if claims.label(found.total[totals.NAME], labels.TOTAL):
        for name in totals.AMOUNT_COLUMNS:
            claims.read(f"{name}_total", found.total[name], convert=parse)
    if claims.label(found.grand_total[totals.NAME], labels.GRAND_TOTAL):
        claims.read("total", found.grand_total["total"], convert=parse)


def _claim_total_header(claims: Claims, found: totals.Totals) -> bool:
    if totals.BASE in found.header.cells:
        return claim_header(claims, found.header, TOTAL_LABELS)
    return claim_header(claims, found.header, JOINED_TOTAL_LABELS)


def read_offices(claims: Claims, table: OfficeTable, decimals: int) -> None:
    """Reads the first table of the post offices."""
    is_known = claims.label(table.title, labels.OFFICES)
    if not claim_header(claims, table.header, OFFICE_LABELS) or not is_known:
        return
    for row in table.rows:
        if understand_office(row, decimals):
            _read_office(claims, row, decimals)
            claims.found["offices"] = "read"


def _read_office(claims: Claims, row: OfficeRow, decimals: int) -> None:
    fields = claims.document.data.add_row("offices")
    agreement = row.cells.get(AGREEMENT)
    fields.read(AGREEMENT, agreement, convert=parse_document_number)
    fields.read(NAME, *row.name)
    for name in ("period_start", "period_end"):
        fields.read(name, row.cells[name], convert=parse_date)
    for name in (NET, "gross", "reduced_net", "reduced_gross"):
        fields.read(name, row.cells[name], convert=make_amount_parser(decimals))
    labels.STATUS.warn_about_lines(claims.document, row.name)


def read_details(claims: Claims, table: DetailTable, decimals: int) -> None:
    """Reads the second table of the post offices."""
    is_known = claims.label(table.title, labels.DETAILS)
    if not claim_header(claims, table.header, DAY_LABELS) or not is_known:
        return
    for row in table.rows:
        if understand_details(row, decimals):
            _read_days(claims, row, decimals)
    parse = make_amount_parser(decimals)
    label = table.total.get(AGREEMENT)
    if label and claims.label(label, labels.TOTAL):
        claims.read("office_details_total", table.total[NET], convert=parse)


def _read_days(claims: Claims, row: DetailRow, decimals: int) -> None:
    fields = claims.document.data.add_row("office_details")
    fields.read(AGREEMENT, row.agreement, convert=parse_document_number)
    fields.read(NAME, *row.name)
    parse = make_amount_parser(decimals)
    for cells in row.days:
        day = fields.add_row("days")
        day.read(DAY, cells[DAY], convert=parse_date)
        day.read(NET, cells[NET], convert=parse)
