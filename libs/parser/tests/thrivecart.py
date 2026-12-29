"""Reads made-up invoices for the tests of Invoice / ThriveCart."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_carts import PAGE_BREAK, MadeCart, MadeRow, make_cart

PLAIN = MadeCart()


def vary(**changes: Any) -> MadeCart:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def break_page(row: MadeRow) -> MadeRow:
    """Moves a row to the next page."""
    first, *others = row.names
    return replace(row, names=(PAGE_BREAK + first, *others))


def read_complete(cart: MadeCart) -> Complete:
    return parse_as(Complete, make_cart(cart), SHIPPED_LIBRARY)


def read_fields(cart: MadeCart) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(cart).data.model_dump(mode="json", exclude_none=True)


def list_warnings(cart: MadeCart) -> list[str]:
    return [warning.code for warning in read_complete(cart).warnings]


def list_leftovers(cart: MadeCart) -> list[str]:
    answer = parse_as(Incomplete, make_cart(cart), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def is_left(text: str, cart: MadeCart) -> bool:
    """Tells whether a text is in the leftovers, maybe with others."""
    return any(text in leftover for leftover in list_leftovers(cart))
