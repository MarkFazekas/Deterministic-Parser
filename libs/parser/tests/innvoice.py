"""Reads made-up documents for the tests of Invoice / Innvoice."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, ParseResult
from made_innvoice import Lines, MadeInvoice, MadeItem, make_invoice, split

if TYPE_CHECKING:
    from collections.abc import Mapping

    Changes = Mapping[int, object]

PLAIN = MadeInvoice()
# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = MadeInvoice(
    title=("DIGITAL", "BILL"),
    number_label="Mark",
    seller_details=(
        "Fiscal code: 00000081-0-00",
        "Union code: XX00000081",
        "Money goes to: XX00 00000000-00000081-00000000",
    ),
    buyer_details=("Fiscal code: 00000313-0-00",),
    term_labels=("Settled by", "Written", "Handed over", "Settle until"),
    header=("Goods", "Count", "Measure", "One costs", "Bare/worth", "Levy", "Levy/worth", "Whole/worth"),
    summary=("Levy", "Bare worth", "Levy worth", "Whole worth"),
    total=("Together", "4 580 Ft", "750 Ft", "5 330 Ft"),
    payable="To settle",
    notes=("0% - MGN: Margin scheme", "Made from 730000473.", "", "Thank you."),
)
PROFORMA = replace(
    PLAIN,
    title=("PROFORMA", "INVOICE"),
    number="730000473",
    foot_number="730000473",
    term_labels=("Payment method", "Invoice date", "", "Payment due"),
    terms=("bank transfer", "2031.05.08.", "", "2031.05.21."),
    notes=("Proforma: 730000473",),
)
BOTH = pytest.mark.parametrize("invoice", [PLAIN, FOREIGN])
# What each document with unknown labels causes.
USUAL = frozenset(("unknown_label", "unknown_kind"))


def change[Parts: tuple[Any, ...]](parts: Parts, changes: Changes) -> Parts:
    """Puts other parts at some places."""
    changed = list(parts)
    for place, part in changes.items():
        changed[place] = part
    return cast("Parts", tuple(changed))


def vary(invoice: MadeInvoice = PLAIN, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(invoice, **changes)


def with_terms(invoice: MadeInvoice, changes: Changes) -> MadeInvoice:
    """Changes some values of the row with the payment method and the dates."""
    return vary(invoice, terms=change(invoice.terms, changes))


def with_note(invoice: MadeInvoice, line: str) -> MadeInvoice:
    """Adds a line below the notes."""
    return vary(invoice, notes=(*invoice.notes, line))


def with_last_item(invoice: MadeInvoice, **changes: Lines) -> MadeInvoice:
    """Changes the texts of the last item."""
    first, last = invoice.items
    return vary(invoice, items=(first, last._replace(**changes)))


def with_stray(invoice: MadeInvoice, left: float, top: float, text: str) -> MadeInvoice:
    """Adds a text at a place of the first page."""
    return vary(invoice, extra=((1, left, top, text, 8),))


def group(number: int) -> str:
    """Prints a number such as "12 500"."""
    return f"{number:,}".replace(",", " ")


def with_cells(invoice: MadeInvoice, changes: Changes, place: int = 0) -> MadeInvoice:
    """Changes some values of an item."""
    item = invoice.items[place]
    changed = item._replace(cells=change(item.cells, changes))
    return vary(invoice, items=change(invoice.items, {place: changed}))


def with_one_item(invoice: MadeInvoice, cells: str, symbol: str = " Ft") -> MadeInvoice:
    """Leaves one item with these values, with a summary that agrees with it."""
    printed = split(cells)
    net, rate, vat, gross = printed[3:]
    amounts = [f"{amount}{symbol}" for amount in (net, vat, gross)]
    return vary(
        invoice,
        items=(MadeItem(("Old lantern",), printed),),
        rates=((rate, *amounts),),
        total=(invoice.total[0], *amounts),
        amount=amounts[-1],
    )


def with_many_items(invoice: MadeInvoice, count: int) -> MadeInvoice:
    """Fills pages with equal items."""
    cells = split("1|pcs|100,00|100|20 %|20|120")
    totals = (100 * count, 20 * count, 120 * count)
    amounts = [f"{group(total)} Ft" for total in totals]
    names = [f"Lantern number {place + 1}" for place in range(count)]
    return vary(
        invoice,
        items=tuple(MadeItem((name,), cells) for name in names),
        rates=(("20 %", *amounts),),
        total=(invoice.total[0], *amounts),
        amount=amounts[-1],
    )


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_incomplete(invoice: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]


def list_items(invoice: MadeInvoice) -> list[str]:
    """Lists the names of the items."""
    return [item["name"] for item in read_fields(invoice)["items"]]


def list_warnings(invoice: MadeInvoice) -> list[str]:
    """Lists the codes, but not those that each document with unknown labels has."""
    usual = USUAL if invoice.title == FOREIGN.title else frozenset[str]()
    codes = [warning.code for warning in read_complete(invoice).warnings]
    return [code for code in codes if code not in usual]


def find_messages(answer: ParseResult, code: str) -> str:
    """Joins the messages of one kind of warning."""
    found = [warning.message for warning in answer.warnings if warning.code == code]
    return "\n".join(found)
