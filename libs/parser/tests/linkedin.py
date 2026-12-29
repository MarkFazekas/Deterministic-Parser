"""Reads made-up invoices for the tests of Invoice / LinkedIn."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_linkedin import MadeCell, MadeInvoice, MadeItem, make_invoice

PLAIN = MadeInvoice()
FREE = "EUR0.00"


def vary(plain: MadeInvoice = PLAIN, /, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of an invoice."""
    return replace(plain, **changes)


def vary_cell(row: str, place: int, cell: MadeCell) -> MadeInvoice:
    """Replaces a label with its value in one of the two rows at the top."""
    cells = list(getattr(PLAIN, row))
    cells[place] = cell
    return vary(**{row: tuple(cells)})


def vary_text(row: str, place: int, text: str) -> MadeInvoice:
    """Replaces a value in one of the two rows at the top."""
    label, _ = getattr(PLAIN, row)[place]
    return vary_cell(row, place, (label, (text,)))


def vary_total(place: int, label: str = "", amount: str = "") -> MadeInvoice:
    """Replaces a label or an amount of the totals."""
    totals = list(PLAIN.totals)
    usual_label, usual_amount = totals[place]
    totals[place] = (label or usual_label, amount or usual_amount)
    return vary(totals=tuple(totals))


def vary_item(place: int, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a row of the table."""
    items = list(PLAIN.items)
    items[place] = replace(items[place], **changes)
    return vary(items=tuple(items))


def make_items(count: int, details: int = 0) -> tuple[MadeItem, ...]:
    """Makes items that cost nothing, each with some paragraphs of details."""
    texts = [f"Part {number}" for number in range(details)]
    workshop = PLAIN.items[0]
    plain = replace(workshop, details=tuple(texts), rate=FREE, price=FREE)
    names = [f"Thing {number}" for number in range(count)]
    return tuple(replace(plain, name=(name,)) for name in names)


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def read_notes(invoice: MadeInvoice) -> list[str]:
    return [text.text for text in read_complete(invoice).variable_texts if text.name == "note"]


def list_warnings(invoice: MadeInvoice) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    answer = parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]
