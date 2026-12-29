"""Reads made-up documents of the older design for the tests of Invoice / billingo."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, UnknownLayout, parse_pdf
from made_billingo_grey import CODE_ROW, MadeInvoice, make_invoice
from made_billingo_grey import KITE as MADE_KITE

if TYPE_CHECKING:
    from made_billingo import Lines

PLAIN = MadeInvoice()
KITE = MADE_KITE


def vary(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain document."""
    return replace(PLAIN, **changes)


def vary_row(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some cells of the first row."""
    return vary(rows=(replace(KITE, **changes), CODE_ROW))


def change_number(place: int, printed: str) -> Lines:
    """Changes one of the numbers of the first row."""
    numbers = list(KITE.numbers)
    numbers[place] = printed
    return tuple(numbers)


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
