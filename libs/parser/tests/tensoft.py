"""Reads made-up documents for the tests of Invoice / TenSoft."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, ParseResult
from made_tensoft import USUAL, Lines, MadeInvoice, MadeItem, make_invoice, split

if TYPE_CHECKING:
    from collections.abc import Mapping

    Changes = Mapping[int, object]

PLAIN = MadeInvoice()
FIRST_ITEM = PLAIN.items[0]
# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = MadeInvoice(
    title="BILL",
    party_labels=("From:", "To:"),
    seller_tax="Fiscal code: 00000081-0-00",
    seller_contacts=(
        "Call: +00 555 0181",
        "Money goes to: 00000000-00000081-00000000",
        "World account: XX-00-00000000-00000081-00000000",
        "E-mail: kites@example.com",
        "Web: kites.example.com",
    ),
    buyer_tax="Fiscal code: 00000313-0-00",
    term_labels=("Settled by", "Handed over", "Settle until", "Written", "Booked", "Mark"),
    header=("Goods and work", "Count", "Measure", "One costs", "Bare worth", "Levy", "Levy worth", "Whole worth"),
    items=(FIRST_ITEM._replace(identifier=("Mark of it: K-81",)), PLAIN.items[1]),
    rate_label="Together/All:",
    total_labels=("All bare worth:", "All levy:", "All worth:", "To settle:"),
)
BOTH = pytest.mark.parametrize("invoice", [PLAIN, FOREIGN])
# What each document with unknown labels causes.
USUAL_WARNINGS = frozenset(("unknown_label", "unknown_kind"))


def change[Parts: tuple[Any, ...]](parts: Parts, changes: Changes) -> Parts:
    """Puts other parts at some places."""
    changed = list(parts)
    for place, part in changes.items():
        changed[place] = part
    return cast("Parts", tuple(changed))


def vary(invoice: MadeInvoice = PLAIN, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(invoice, **changes)


def with_term(invoice: MadeInvoice, place: int, term: str) -> MadeInvoice:
    """Changes a value of the row with the payment method, the dates and the number."""
    return vary(invoice, terms=change(invoice.terms, {place: term}))


def with_stray(invoice: MadeInvoice, left: float, baseline: float, text: str, size: float = USUAL) -> MadeInvoice:
    """Adds a text at a place of the first page."""
    return vary(invoice, extra=((1, left, baseline, text, size),))


def with_item(invoice: MadeInvoice, place: int = 0, **changes: Lines) -> MadeInvoice:
    """Changes the texts of an item."""
    changed = invoice.items[place]._replace(**changes)
    return vary(invoice, items=change(invoice.items, {place: changed}))


def with_cells(invoice: MadeInvoice, changes: Changes, place: int = 0) -> MadeInvoice:
    """Changes some values of an item."""
    cells = change(invoice.items[place].cells, changes)
    return with_item(invoice, place, cells=cells)


def with_more_items(invoice: MadeInvoice, item: MadeItem) -> MadeInvoice:
    """Adds an item below the others."""
    return vary(invoice, items=(*invoice.items, item))


def with_total(invoice: MadeInvoice, place: int, amount: str) -> MadeInvoice:
    """Changes one of the three totals or the amount payable."""
    return vary(invoice, totals=change(invoice.totals, {place: amount}))


def with_contact(invoice: MadeInvoice, place: int, *lines: str) -> MadeInvoice:
    """Puts other lines at the place of one below the address of the seller."""
    contacts = invoice.seller_contacts
    above = contacts[:place]
    below = contacts[place + 1 :]
    return vary(invoice, seller_contacts=(*above, *lines, *below))


def with_identifier(invoice: MadeInvoice, *parts: str) -> MadeInvoice:
    """Changes the identifier behind its label."""
    printed = invoice.items[0].identifier[0]
    label, _, _ = printed.rpartition(" ")
    first = f"{label} {parts[0]}".strip()
    return with_item(invoice, identifier=(first, *parts[1:]))


def with_one_item(invoice: MadeInvoice, cells: str, symbol: str = " Ft") -> MadeInvoice:
    """Leaves one item with these values, with totals that agree with it."""
    printed = split(cells)
    net, rate, vat, gross = printed[3:]
    return vary(
        invoice,
        items=(MadeItem(("Old kite",), printed),),
        rates=((net, rate, vat, gross),),
        totals=(net, vat, gross, f"{gross}{symbol}"),
    )


def with_many_items(invoice: MadeInvoice, count: int) -> MadeInvoice:
    """Fills pages with equal items."""
    cells = split("1.00|pcs|100.00|100.00|20%|20.00|120.00")
    amounts = [count * amount for amount in (100, 20, 120)]
    net, vat, gross = (f"{amount:,}.00" for amount in amounts)
    names = [f"Kite number {place + 1}" for place in range(count)]
    return vary(
        invoice,
        items=tuple(MadeItem((name,), cells) for name in names),
        rates=((net, "20%", vat, gross),),
        totals=(net, vat, gross, f"{gross} Ft"),
    )


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_incomplete(invoice: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    """Returns the leftovers of an incomplete parse."""
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]


def list_warnings(invoice: MadeInvoice) -> list[str]:
    """Returns the codes of the warnings of a complete parse, without those that unknown labels cause."""
    codes = [warning.code for warning in read_complete(invoice).warnings]
    return [code for code in codes if code not in USUAL_WARNINGS]


def find_messages(answer: ParseResult, code: str) -> str:
    """Joins the messages of one kind of warning."""
    found = [warning.message for warning in answer.warnings if warning.code == code]
    return "\n".join(found)
