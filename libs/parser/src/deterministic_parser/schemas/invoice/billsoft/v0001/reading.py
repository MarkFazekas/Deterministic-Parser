"""Reads everything with an amount, and the sentences below the total."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import derive_currency
from deterministic_parser.schemas.invoice.billsoft.v0001.items import read_item, read_rate, split_names
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import (
    COLUMNS,
    PAYABLE,
    SUMMARY_COLUMNS,
    TOTAL,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.mistakes import find_mistakes, is_proved
from deterministic_parser.schemas.invoice.billsoft.v0001.numbers_in_rows import (
    Group,
    Item,
    understand_all,
    understand_group,
    understand_item,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.values import Money, leave_out_brackets, parse_total

if TYPE_CHECKING:
    from collections.abc import Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.body import Body
    from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.billsoft.v0001.items import Name
    from deterministic_parser.schemas.invoice.billsoft.v0001.summary import Summary

    # An item is missing if one of its values does not have its form.
    Items = Sequence[Item | None]

BY_ORDER = "The labels are not known and no quantity has a unit, so only the order tells the quantity and the unit price apart."


def read_body(claims: Claims, body: Body) -> Decimal | None:
    """Reads the items and the summary, and returns the amount payable.

    In an unknown language, only the amounts prove what the columns and the rows are. So nothing is read unless all of
    them agree, and at least one of them is not zero.
    """
    summary = body.summary
    money = parse_total(summary.payable.rest.text) if summary else None
    if summary is None or money is None:
        return None
    items = [understand_item(row, money) for row in body.rows]
    groups = [understand_group(row, money) for row in summary.groups]
    numbers = understand_all(items, groups, summary, money)
    mistakes = list(find_mistakes(numbers)) if numbers else []
    if claims.is_foreign and not is_proved(numbers, mistakes):
        return None
    for mistake in mistakes:
        claims.document.warn(*mistake, summary.payable.label.page)
    if body.header and _claim_labels(claims, body.header, COLUMNS):
        names = split_names(claims.document.pages, body.rows)
        _read_items(claims, items, names, money)
    if _claim_labels(claims, summary.header, SUMMARY_COLUMNS):
        _read_groups(claims, groups, money)
    _read_totals(claims, summary, money)
    return money.amount


def _read_items(claims: Claims, items: Items, names: Sequence[Name], money: Money) -> None:
    units = []
    for name, item in zip(names, items, strict=True):
        if item:
            read_item(claims, item, name, money)
            units.append(item.unit)
    if claims.is_foreign and units and not any(units):
        claims.document.warn("quantity_by_order", BY_ORDER)


def _claim_labels(claims: Claims, printed: Sequence[Text], labels: Sequence[Label]) -> bool:
    # All of them, even after one that is not known.
    are_claimed = tuple(map(claims.label, printed, labels, strict=True))
    return all(are_claimed)


def _read_groups(claims: Claims, groups: Sequence[Group | None], money: Money) -> None:
    for group in filter(None, groups):
        fields = claims.document.data.add_row("vat_rates")
        read_rate(fields, group.printed, group.rate, ("rate", "code"))
        fields.read("name", group.meaning, convert=leave_out_brackets)
        row = group.row
        fields.read("net", row.net, convert=money.parse)
        fields.read("vat", row.vat, convert=money.parse)
        fields.read("gross", row.gross, convert=money.parse_with_symbol)


def _read_totals(claims: Claims, summary: Summary, money: Money) -> None:
    fields = claims.document.data
    if claims.label(summary.total.name, TOTAL):
        fields.read("net_total", summary.total.net, convert=money.parse)
        fields.read("vat_total", summary.total.vat, convert=money.parse)
        fields.read("gross_total", summary.total.gross, convert=money.parse_with_symbol)
    if claims.label(summary.payable.label, PAYABLE):
        fields.read("total", summary.payable.rest, convert=lambda _: money.amount)
        derive_currency(claims.document, money.symbol, summary.payable.label.page)
