"""Reads made-up invoices for the tests of Invoice / Rounded Table."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_rounded_tables import PAGE_BREAK, MadeItem, MadeRoundedTable, make_rounded_table

PLAIN = MadeRoundedTable()


def vary(**changes: Any) -> MadeRoundedTable:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def vary_detail(index: int, line: str) -> MadeRoundedTable:
    """Changes one line of the details."""
    details = list(PLAIN.details)
    details[index] = line
    return vary(details=tuple(details))


def vary_total(index: int, label: str, amount: str) -> MadeRoundedTable:
    """Changes one row of the totals."""
    totals = list(PLAIN.totals)
    totals[index] = (label, amount)
    return vary(totals=tuple(totals))


def sell(amount: str, *, quantity: str = "1", total: str = "", zero: str = "€0") -> MadeRoundedTable:
    """Makes an invoice with one item without VAT."""
    total = total or amount
    # Wide columns, so that a long currency code does not touch the next column.
    return vary(
        edges=(48, 280, 316, 430, 547.4),
        items=(MadeItem(quantity=quantity, price=amount, tax=zero, total=total),),
        totals=(("Total excl. VAT", total), ("VAT 0%", zero), ("Total incl. VAT", total)),
    )


def sell_many(count: int, page_break: int | None = None) -> MadeRoundedTable:
    """Makes an invoice with many items, one of which can start a new page."""
    names = [f"Lantern {number}" for number in range(count)]
    if page_break is not None:
        names[page_break] = PAGE_BREAK + names[page_break]
    totals = (
        ("Total excl. VAT", f"€{10 * count}.00"),
        ("VAT 20%", f"€{2 * count}.00"),
        ("Total incl. VAT", f"€{12 * count}.00"),
    )
    items = [MadeItem(name=name) for name in names]
    return vary(items=tuple(items), totals=totals)


def read_complete(invoice: MadeRoundedTable) -> Complete:
    return parse_as(Complete, make_rounded_table(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeRoundedTable) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeRoundedTable) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def list_leftovers(invoice: MadeRoundedTable) -> list[str]:
    answer = parse_as(Incomplete, make_rounded_table(invoice), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def is_left(text: str, invoice: MadeRoundedTable) -> bool:
    """Tells whether a text is in the leftovers, maybe with others."""
    return any(text in leftover for leftover in list_leftovers(invoice))
