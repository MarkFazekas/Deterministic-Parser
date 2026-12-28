"""Reads made-up invoices for the tests of Invoice / Wise Web."""

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_invoices import MadeInvoice, make_invoice

PLAIN = MadeInvoice()
# The same in another language: nobody knows a single label but those that both languages have.
FOREIGN = MadeInvoice(
    title="Bill",
    labels=("REFERENCE", "ISSUED", "PAY BEFORE", "CUSTOMER", "SUPPLIER", "ORDER"),
    header=("Description", "Price", "Count", "Sum"),
    rows=(
        ("NET AMOUNT", "$ 92.50"),
        ("REBATE", "$ -10"),
        ("VAT RATE", "10 %"),
        ("VAT", "$ 8.25"),
        ("DELIVERY", "$ 5"),
    ),
    total=("TO PAY", "US$ 95.75"),
    terms=("NOTES", *PLAIN.terms[1:]),
    bank=("PAY INTO", *PLAIN.bank[1:]),
)


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON."""
    return read_complete(invoice).data.model_dump(mode="json")


def read_incomplete(invoice: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]
