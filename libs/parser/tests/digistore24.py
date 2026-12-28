"""Reads made-up invoices for the tests of Invoice / Digistore24."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_sales import MadeSale, make_sale

PLAIN = MadeSale()


def vary(**changes: Any) -> MadeSale:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def read_complete(sale: MadeSale) -> Complete:
    return parse_as(Complete, make_sale(sale), SHIPPED_LIBRARY)


def read_fields(sale: MadeSale) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(sale).data.model_dump(mode="json", exclude_none=True)


def list_warnings(sale: MadeSale) -> list[str]:
    return [warning.code for warning in read_complete(sale).warnings]


def read_incomplete(sale: MadeSale) -> Incomplete:
    return parse_as(Incomplete, make_sale(sale), SHIPPED_LIBRARY)


def list_leftovers(sale: MadeSale) -> list[str]:
    return [leftover.text for leftover in read_incomplete(sale).leftovers]
