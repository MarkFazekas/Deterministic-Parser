"""Reads made-up phone bills for the tests of Invoice / Yettel."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, ParseResult, parse_pdf
from made_yettel import make_bill
from made_yettel_amounts import FOG_HORN, MadeGroup, MadeItem, MadePhone
from made_yettel_pages import MadeBill, Stray

if TYPE_CHECKING:
    from deterministic_parser.result import ParseWarning

# Labels that the schema does not know, so that the document counts as one in another language.
FOREIGN_LABELS = MappingProxyType(
    {
        "Invoice payer": "Who settles",
        "Buyer name, address": "Who gets it",
        "Tax administration number": "Fiscal code",
        "Bank account": "Money goes to",
        "Customer service": "Help",
        "Invoiced period": "From when to when",
        "Date of bill": "Written",
        "Pay no later than": "Settle until",
        "Day of supply": "Handed over",
        "Way to pay": "Settled by",
        "Bill number": "Mark",
        "number": "sign",
        "Invoicing number": "Ledger sign",
        "To pay": "To settle",
        "To pay @": "To settle @",
        "Fees of the period": "What this month costs",
        "Net amount": "Bare worth",
        "VAT amount": "Levy worth",
        "Total": "Together",
        "Fees of services at SIM level": "What each card costs",
        "Fees of telecom services": "What talking costs",
        "Items that change the amount to pay": "What makes it more or less",
        "No item changes the amount to pay": "Nothing makes it more or less",
        "Your tax number": "Your fiscal code",
        "Your ID for direct debit": "Your sign at the bank",
        "Scan this QR code to pay by bank card online!": "Hold a camera here",
        "Bill annex": "More sheets",
        "Mobile number": "Card",
        "Telecom services": "Talking",
        "Description": "Goods",
        "Period": "When",
        "Number/of calls/pcs": "How/often/it rang",
        "Invoiced/quantity": "How/many",
        "Invoiced/unit": "Measure/used",
        "Net/unit price/@": "One/costs/@",
        "VAT/rate %": "Levy/part",
        "Net/amount @": "Bare/worth @",
        "VAT/amount @": "Levy/worth @",
        "Total @": "Together @",
        "There are no fees to invoice.": "Nothing was used.",
        "All fees at SIM level": "Card in all",
        "mobile number fees": "card costs",
        "Bill summary": "In short",
        "Summary by SIM and by bill": "Card by card",
        "Telecom/services @": "Talking @",
        "Non-telecom/services @": "Other/goods @",
        "Items that change/the payment @": "More/or less @",
        "Fees in total": "All cards",
        "Settlement information": "What was settled",
        "Date": "Day",
        "Balance at the last invoice (invoice number:|)": "Open before (mark:|)",
        "Financial settlements": "Money that came",
        "Remaining balance": "Still open",
        "Balance of this invoice": "Open now",
        "Closing balance": "Open in all",
        "Payments received and processed until @ are listed here.": "Money that came up to @ is above.",
        "VAT summary": "Levies",
        "VAT rates of telecom services": "Levies on talking",
        "Tax rate": "Part",
        "VAT base @": "Of what @",
        "VAT amount @": "Levy worth @",
        "VAT rate": "levy",
    }
)
PLAIN = MadeBill()
FOREIGN = MadeBill(
    labels=FOREIGN_LABELS,
    title="Slip / Invoice",
    copy_note="First slip 1 (1/1)",
)
KNOWN_OR_NOT = (PLAIN, FOREIGN)
BOTH = pytest.mark.parametrize("bill", KNOWN_OR_NOT, ids=["known", "foreign"])
# What each document with unknown labels causes.
USUAL = frozenset(("unknown_label", "unknown_kind"))


def vary(bill: MadeBill = PLAIN, **changes: Any) -> MadeBill:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(bill, **changes)


def edit(bill: MadeBill, old: str, new: str, *places: int) -> MadeBill:
    """Prints another text in place of one, everywhere or only at one place, counted from 0."""
    change = (old, new, *places)
    return vary(bill, edits=(*bill.edits, change))


def with_stray(bill: MadeBill, *strays: Stray) -> MadeBill:
    """Adds texts at any place."""
    return vary(bill, extra=strays)


def with_items(bill: MadeBill, *items: MadeItem) -> MadeBill:
    """Leaves one phone number with these items."""
    phone = MadePhone("00-000-0731", (MadeGroup("Every month", items),))
    return vary(bill, phones=(phone,))


def with_many_items(bill: MadeBill, count: int) -> MadeBill:
    """Fills pages with items, each with its own name."""
    names = [f"Lamp {number}" for number in range(count)]
    lamps = [FOG_HORN._replace(names=(name,), price="10,00") for name in names]
    return with_items(bill, *lamps)


def with_one_item(bill: MadeBill, *, name: str = "Fog horn", quantity: str = "2,00", price: str = "50,00") -> MadeBill:
    """Leaves one item."""
    item = MadeItem((name,), quantity, "pcs", price)
    return with_items(bill, item)


def read_complete(bill: MadeBill) -> Complete:
    return parse_as(Complete, make_bill(bill), SHIPPED_LIBRARY)


def read_incomplete(bill: MadeBill) -> Incomplete:
    return parse_as(Incomplete, make_bill(bill), SHIPPED_LIBRARY)


def read_fields(bill: MadeBill) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(bill).data.model_dump(mode="json", exclude_none=True)


def list_leftovers(bill: MadeBill) -> list[str]:
    return [leftover.text for leftover in read_incomplete(bill).leftovers]


def list_items(bill: MadeBill) -> list[dict[str, Any]]:
    """Lists the items of the first phone number."""
    phone = read_fields(bill)["phone_numbers"][0]
    return [item for group in phone["groups"] for item in group["items"]]


def list_warnings(bill: MadeBill) -> list[str]:
    """Lists the codes, but not those that each document with unknown labels has."""
    warnings = read_complete(bill).warnings
    if bill.title == FOREIGN.title:
        # Nobody knows the line about the copy either.
        warnings = tuple(warning for warning in warnings if not _is_usual(warning))
    return [warning.code for warning in warnings]


def _is_usual(warning: ParseWarning) -> bool:
    return warning.code in USUAL or FOREIGN.copy_note in warning.message


def find_messages(answer: ParseResult, code: str) -> str:
    """Joins the messages of one kind of warning."""
    found = [warning.message for warning in answer.warnings if warning.code == code]
    return "\n".join(found)


def is_silent(bill: MadeBill, *order: int) -> bool:
    """Tells whether a document, or some of its pages, is complete without a warning about its content."""
    answer = parse_pdf(make_bill(bill, *order), SHIPPED_LIBRARY)
    if not isinstance(answer, Complete):
        return False
    return all(_is_usual(warning) for warning in answer.warnings)
