"""Reads made-up invoices for the tests of Invoice / Hotmart."""

from dataclasses import replace
from typing import Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_course_invoices import CourseInvoice, make_invoice

PLAIN = CourseInvoice()


def vary(**changes: Any) -> CourseInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def read_complete(invoice: CourseInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: CourseInvoice) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: CourseInvoice) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def read_incomplete(invoice: CourseInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def list_leftovers(invoice: CourseInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]
