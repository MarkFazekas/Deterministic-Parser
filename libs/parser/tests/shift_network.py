"""Reads made-up invoices for the tests of Invoice / Shift Network."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_orders import MadeOrder, make_order

PLAIN = MadeOrder()


def vary(**changes: Any) -> MadeOrder:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def read_complete(order: MadeOrder) -> Complete:
    return parse_as(Complete, make_order(order), SHIPPED_LIBRARY)


def read_fields(order: MadeOrder) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(order).data.model_dump(mode="json", exclude_none=True)


def list_warnings(order: MadeOrder) -> list[str]:
    """Lists the codes of the warnings, without the one that a dollar sign always causes."""
    codes = [warning.code for warning in read_complete(order).warnings]
    return [code for code in codes if code != "ambiguous_currency"]


def read_incomplete(order: MadeOrder) -> Incomplete:
    return parse_as(Incomplete, make_order(order), SHIPPED_LIBRARY)


def list_leftovers(order: MadeOrder) -> list[str]:
    return [leftover.text for leftover in read_incomplete(order).leftovers]
