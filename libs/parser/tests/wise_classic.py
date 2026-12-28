"""Reads made-up invoices for the tests of Invoice / Wise Classic."""

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_classic_invoices import ClassicInvoice, make_classic_invoice

PLAIN = ClassicInvoice()
# The same with labels of the totals that nobody knows.
UNKNOWN = ClassicInvoice(
    rows=(
        ("NET", "$92.50"),
        ("REBATE", "-$10.00"),
        ("VAT RATE", "10%"),
        ("VAT", "$8.25"),
    ),
    total=("TO PAY", "$90.75"),
)


def read_complete(invoice: ClassicInvoice) -> Complete:
    return parse_as(Complete, make_classic_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: ClassicInvoice) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON."""
    return read_complete(invoice).data.model_dump(mode="json")


def read_incomplete(invoice: ClassicInvoice) -> Incomplete:
    answer = parse_as(Incomplete, make_classic_invoice(invoice), SHIPPED_LIBRARY)
    assert answer.schema_version.name == "wise-classic"
    return answer


def list_leftovers(invoice: ClassicInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]
