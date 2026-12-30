"""Reads made-up documents for the tests of Invoice / DHL Duty."""

from typing import TYPE_CHECKING, Any

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, parse_pdf
from made_dhl_duty import MadeInvoice, make_invoice

if TYPE_CHECKING:
    from deterministic_parser import ParseResult

PLAIN = MadeInvoice()
# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = PLAIN.write(
    title="Bill",
    buyer="Parcel goes to :",
    buyer_tax_number="Fiscal code: XX00000317",
    partner_label="Client key",
    number_label="Bill mark",
    waybill_label="Parcel mark",
    date_label="Written",
    due_label="Settle until",
    shipment="About the parcel",
    sender_label="From airport:",
    receiver_label="To airport:",
    contents_label="Inside:",
    declaration_label="Border mark:",
    supply_label="Handed over:",
    consignee_label="Goes to:",
    billing="About the bill PPT0000719",
    item_header_0="What we did",
    item_header_1="Count",
    item_header_2="One costs",
    item_header_3="Bare",
    item_header_4="Levy %",
    item_header_5="Levy",
    item_header_6="Whole",
    total_label="Together:",
    breakdown="About the levy",
    rate_header_0="Key",
    rate_header_1="What it means",
    rate_header_2="Levy%",
    rate_header_3="Levied sum",
    rate_header_4="Levy",
    breakdown_label="Whole levy",
    public="Paid to the state",
    charge_header="What the state wants",
    amount_header="Sum",
    duty_label="Border fee for border mark 31XX0071TEST9",
    import_label="Border levy for border mark 31XX0071TEST9",
    public_total_label="State together",
    own_label="Our own work",
    payable_label="Everything together",
    remarks_label="Hints",
    payment_label="Settled by:",
    currency="Left to settle: HUF",
)
BOTH = pytest.mark.parametrize("invoice", [PLAIN, FOREIGN])
# What each document with unknown labels causes.
USUAL = frozenset(("unknown_label", "unknown_kind"))


def reshape(invoice: MadeInvoice, name: str, form: str) -> MadeInvoice:
    """Puts something before or behind a text, such as "{} Paid"."""
    text = form.format(invoice.texts[name].text)
    return invoice.write(**{name: text})


def exchange(invoice: MadeInvoice, first: str, second: str) -> MadeInvoice:
    """Exchanges two texts."""
    texts = invoice.texts
    changes = {first: texts[second].text, second: texts[first].text}
    return invoice.write(**changes)


def empty(row: str, place: int) -> str:
    """Leaves out a value of a row."""
    parts = row.split("|")
    parts[place] = ""
    return "|".join(parts)


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeInvoice) -> list[str]:
    """Lists the codes of a complete parse, but not those that each document with unknown labels has."""
    is_foreign = invoice.texts["title"] == FOREIGN.texts["title"]
    codes = [warning.code for warning in read_complete(invoice).warnings]
    return [code for code in codes if not is_foreign or code not in USUAL]


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    answer = parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def is_noticed(invoice: MadeInvoice) -> bool:
    """Tells whether a document is incomplete or has a warning that others do not have."""
    answer: ParseResult = parse_pdf(make_invoice(invoice), SHIPPED_LIBRARY)
    codes = {warning.code for warning in answer.warnings}
    return isinstance(answer, Incomplete) or bool(codes - USUAL)
