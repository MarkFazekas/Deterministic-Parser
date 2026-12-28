"""Reads made-up invoices for the tests of Invoice / Wise Classic."""

from dataclasses import replace

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_classic_invoices import ClassicInvoice, make_classic_invoice

PLAIN = ClassicInvoice()
# The same in another language: nobody knows a single label but one that both languages have.
FOREIGN = ClassicInvoice(
    title="Bill",
    buyer=("CUSTOMER", *PLAIN.buyer[1:]),
    number=("REFERENCE", "A-17"),
    day=("ISSUED", "12/27/2026"),
    header=(("", "", "", ""), ("DESCRIPTION", "PRICE", "COUNT", "SUM")),
    rows=(
        ("NET", "$92.50"),
        ("REBATE", "-$10.00"),
        ("VAT RATE", "10%"),
        ("VAT", "$8.25"),
    ),
    total=("TO PAY", "$90.75"),
    terms=("CONDITIONS", *PLAIN.terms[1:]),
    bank=("ACCOUNT", *PLAIN.bank[1:]),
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


def change_chair(*numbers: str, description: str = "Garden chair") -> ClassicInvoice:
    """Changes the first of the two items."""
    _, second = PLAIN.items
    return replace(PLAIN, items=((description, *numbers), second))
