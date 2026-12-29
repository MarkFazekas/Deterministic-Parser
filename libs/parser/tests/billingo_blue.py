"""Reads made-up documents for the tests of Invoice / billingo in its blue design."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, UnknownLayout, parse_pdf
from made_billingo_blue import CODE_ROW, MadeInvoice, MadeRow, make_invoice

if TYPE_CHECKING:
    from made_billingo_blue import Lines

PLAIN = MadeInvoice()
LANTERN = MadeRow()


def vary(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain document."""
    return replace(PLAIN, **changes)


def vary_row(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some cells of the first row."""
    return vary(rows=(replace(LANTERN, **changes), CODE_ROW))


def change_number(place: int, printed: str) -> Lines:
    """Changes one of the numbers of the first row."""
    numbers = list(LANTERN.numbers)
    numbers[place] = printed
    return tuple(numbers)


def make_single(numbers: Lines, net: str, vat: str, total: str) -> MadeInvoice:
    """Makes a document with one row."""
    rates = ((f"{numbers[3]} {{rate_line}}", vat),)
    row = MadeRow(numbers=numbers)
    return vary(rows=(row,), rates=rates, net_total=net, total=total)


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeInvoice) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def read_incomplete(invoice: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]


def is_unknown(invoice: MadeInvoice) -> bool:
    """Tells whether no schema reads the document, which is as safe as a leftover."""
    return isinstance(parse_pdf(make_invoice(invoice), SHIPPED_LIBRARY), UnknownLayout)
