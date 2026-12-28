"""Reads made-up invoices for the tests of Invoice / Hotmart."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_course_invoices import CourseInvoice, make_invoice

if TYPE_CHECKING:
    from made_course_invoices import MadeItem

PLAIN = CourseInvoice()


def vary(**changes: Any) -> CourseInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def make_totals(total: str, zero: str) -> tuple[tuple[str, str], ...]:
    """Makes the totals of an invoice without tax and fee."""
    return (
        ("Subtotal", total),
        ("VAT Total  (0.00%)", zero),
        ("Installment fee", zero),
        ("Amount is paid in full", total),
    )


def with_symbol(symbol: str, amount: str) -> CourseInvoice:
    """Makes an invoice with one item whose amounts have another symbol."""
    _, point, decimals = amount.partition(".")
    zeros = "0" * len(decimals)
    printed = f"{symbol} {amount}"
    item: MadeItem = ("1", ("Clay",), "1", printed, printed)
    totals = make_totals(printed, f"{symbol} 0{point}{zeros}")
    return vary(items=(item,), totals=totals, small=())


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
