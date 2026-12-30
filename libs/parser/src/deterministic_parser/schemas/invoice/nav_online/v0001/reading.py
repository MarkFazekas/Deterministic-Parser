"""Reads the items and the summary, whose amounts tell in an unknown language what each of them is."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.nav_online.v0001.header import COLUMN_LABELS
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import (
    GROSS_TOTAL,
    NET_TOTAL,
    PAYABLE,
    STATUS,
    SUMMARY,
    VAT_GROUPS,
    VAT_TOTAL,
    has_label,
)
from deterministic_parser.schemas.invoice.nav_online.v0001.mistakes import find_mistakes
from deterministic_parser.schemas.invoice.nav_online.v0001.values import parse_quantity, parse_vat_rate
from deterministic_parser.schemas.unusual_numbers import warn_about_quantity

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Fields, Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.amounts import Notation
    from deterministic_parser.schemas.invoice.nav_online.v0001.body import Body
    from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.nav_online.v0001.summary import Group, Summary
    from deterministic_parser.schemas.invoice.nav_online.v0001.table import Row

TOTALS = (
    (NET_TOTAL, "net_total"),
    (VAT_TOTAL, "vat_total"),
    (GROSS_TOTAL, "gross_total"),
    (PAYABLE, "total"),
)
# Such as "pcs". A number behind a space is a text of its own.
UNIT = r"^[^\W\d_](?:(?! [0-9]).)*$"


def read_body(claims: Claims, body: Body, notation: Notation) -> Decimal | None:
    """Reads everything with an amount, and returns the total.

    In an unknown language, only the amounts prove which column has the VAT and which the net amount, and which rows the
    summary has. So nothing is read unless all of them agree.
    """
    if body.summary is None:
        return None
    items = notation.parse_items([row.cells for row in body.rows])
    totals = notation.parse_summary(body.summary)
    if totals is None:
        return None
    mistakes = list(find_mistakes(items, totals, notation.decimals))
    # A product of zero agrees with everything.
    products = [item.row.product for item in items or ()]
    if claims.is_foreign and (mistakes or not any(products)):
        return None
    for mistake in mistakes:
        claims.document.warn(*mistake, body.summary.title.page)
    _read_items(claims, body, notation)
    _read_summary(claims, body.summary, notation)
    _read_groups(claims, body, body.summary.groups, notation)
    return totals.gross


def _read_items(claims: Claims, body: Body, notation: Notation) -> None:
    """Reads the items, unless one of the labels above them is not the expected one."""
    are_clear = [
        claims.label(printed, label)
        for header in body.headers
        for printed, label in zip(header.labels, COLUMN_LABELS, strict=True)
    ]
    for row in body.rows:
        lines = (*row.names, *row.details)
        if all(are_clear) and not any(map(has_label, lines)):
            _read_item(claims.document.data.add_row("items"), row, notation)
            STATUS.warn_about_items(claims.document, row.names)
            STATUS.warn_about_sentences(claims.document, [*row.details, row.cells.unit])
            if not notation.parse_price(row.cells.unit_price.text):
                warn_about_quantity(claims.document, row.cells.quantity)


def _read_item(fields: Fields, row: Row, notation: Notation) -> None:
    cells = row.cells
    fields.read("name", *row.names)
    fields.read("note", *row.details)
    fields.read("quantity", cells.quantity, convert=parse_quantity)
    if cells.unit.search(UNIT):
        fields.read("unit", cells.unit)
    fields.read("unit_price", cells.unit_price, convert=notation.parse_price)
    _read_rate(fields, cells.vat_rate, "vat_rate", "vat_code")
    fields.read("vat", cells.vat_amount, convert=notation.parse_amount)
    fields.read("net", cells.net_amount, convert=notation.parse_amount)
    fields.read("gross", cells.gross_amount, convert=notation.parse_amount)


def _read_rate(fields: Fields, printed: Text, rate: str, code: str) -> None:
    """Reads a rate or a code into the field with its name."""
    found = parse_vat_rate(printed.text)
    if found is None:
        return
    if found.code:
        fields.read(code, printed)
    else:
        fields.read(rate, printed, convert=lambda _: found.rate)


def _read_summary(claims: Claims, summary: Summary, notation: Notation) -> None:
    claims.label(summary.title, SUMMARY)
    for row, (label, name) in zip(summary.totals, TOTALS, strict=True):
        if claims.label(row.label, label):
            claims.document.data.read(name, row.amount, convert=notation.parse_total)


def _read_groups(claims: Claims, body: Body, groups: Sequence[Group], notation: Notation) -> None:
    heading = body.summary.heading if body.summary else None
    if heading is None or not claims.label(heading, VAT_GROUPS):
        return
    for group in groups:
        fields = claims.document.data.add_row("vat_rates")
        _read_rate(fields, group.rate, "rate", "code")
        fields.read("vat", group.amount, convert=notation.parse_total)
        if group.meaning and _is_repeated(group, body.rows):
            fields.read("name", group.meaning)


def _is_repeated(group: Group, rows: Sequence[Row]) -> bool:
    """Tells whether the details of an item with the same code start with its meaning, as the layout prints it."""
    for row in rows:
        details = " ".join(map(str, row.details))
        is_same_code = row.cells.vat_rate.text == group.rate.text
        if is_same_code and details.startswith(str(group.meaning)):
            return True
    return False
