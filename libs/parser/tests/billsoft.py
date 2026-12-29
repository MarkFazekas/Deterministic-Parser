"""Reads made-up documents for the tests of Invoice / Billsoft."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, ParseResult
from made_billsoft import MadeInvoice, MadeItem, make_invoice, make_pages, split

if TYPE_CHECKING:
    from collections.abc import Mapping

    Changes = Mapping[int, object]

PLAIN = MadeInvoice()
KETTLE, SPOUT = PLAIN.items
# The same document with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = MadeInvoice(
    title="Bill",
    copy_note="True copy of the first one",
    seller="Vendor",
    seller_details=(
        "Fiscal code: 00000081-0-00",
        "Money goes to: 00000000-00000081-00000000 (Pretend Bank)",
        "E-mail: kettles@example.org",
    ),
    buyer="Client",
    buyer_details=("Fiscal code: 00000313-0-00",),
    terms=("Settled by", "Written", "Handed over", "Settle until", "MARK"),
    header=("Count", "Off %", "One costs", "Bare", "Levy %", "Levy", "Whole"),
    items=(MadeItem(("Enamel kettle (Ware: 00.73.11)",), KETTLE.cells), SPOUT),
    summary=("Levy %", "Bare", "Levy", "Whole"),
    total=("Together", "4 205", "675", "4 880 Ft"),
    payable="Left to settle: 4 880 Ft",
    words="thus Four thousand eight hundred eighty 00/100",
    copies=("Sheet 1, made 2 times", "Sheet 2 (again), made 2 times"),
)
BOTH = pytest.mark.parametrize("invoice", [PLAIN, FOREIGN])

MANY = 30
# What each document with unknown labels causes.
USUAL = ("unknown_label", "unknown_kind", "dates_by_order")


def change[Parts: tuple[Any, ...]](parts: Parts, changes: Changes) -> Parts:
    """Puts other parts at some places."""
    changed = list(parts)
    for place, part in changes.items():
        changed[place] = part
    return cast("Parts", tuple(changed))


def vary(invoice: MadeInvoice = PLAIN, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of a document."""
    return replace(invoice, **changes)


def with_cells(invoice: MadeInvoice, changes: Changes, place: int = 0) -> MadeInvoice:
    """Changes some values of an item."""
    item = invoice.items[place]
    changed = item._replace(cells=change(item.cells, changes))
    return vary(invoice, items=change(invoice.items, {place: changed}))


def with_groups(invoice: MadeInvoice, changes: Changes, place: int = 0) -> MadeInvoice:
    """Changes some values of a VAT rate in the summary."""
    changed = change(invoice.groups[place], changes)
    return vary(invoice, groups=change(invoice.groups, {place: changed}))


def with_one_item(invoice: MadeInvoice, cells: str) -> MadeInvoice:
    """Leaves one item with these values, with a summary that agrees with it."""
    printed = split(cells)
    net, rate, vat, gross = printed[3:]
    label, _ = invoice.payable.split(":")
    return vary(
        invoice,
        items=(MadeItem(("Old spout",), printed),),
        groups=((rate, net, vat, gross),),
        total=(invoice.total[0], net, vat, gross),
        payable=f"{label}: {gross}",
    )


def with_many_items(invoice: MadeInvoice, count: int = MANY) -> MadeInvoice:
    """Fills pages with equal items, two of them unless there is another number of items."""
    cells = split("1.00 pcs|0 %|100.00|100|20 %|20|120 Ft")
    numbers = range(1, count + 1)
    names = [(f"Kettle number {number}",) for number in numbers]
    label, _ = invoice.payable.split(":")
    amounts = (count * 100, count * 20, count * 120)
    net, vat, gross = map(_group, amounts)
    sums = (net, vat, f"{gross} Ft")
    return vary(
        invoice,
        items=tuple(MadeItem(name, cells) for name in names),
        groups=(("20 %", *sums),),
        total=(invoice.total[0], *sums),
        payable=f"{label}: {sums[-1]}",
    )


def _group(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


def read_complete(*copies: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(*copies), SHIPPED_LIBRARY)


def read_fields(*copies: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(*copies).data.model_dump(mode="json", exclude_none=True)


def list_warnings(*copies: MadeInvoice) -> list[str]:
    """Lists the codes, but not those that each document with unknown labels has."""
    usual = USUAL if copies[0].title == FOREIGN.title else ()
    codes = [warning.code for warning in read_complete(*copies).warnings]
    return [code for code in codes if code not in usual]


def find_messages(answer: ParseResult, code: str) -> str:
    """Joins the messages of one kind of warning."""
    found = [warning.message for warning in answer.warnings if warning.code == code]
    return "\n".join(found)


def pick(fields: Mapping[str, Any], *names: str) -> list[Any]:
    """Returns some fields, in the order of their names."""
    return [fields.get(name) for name in names]


def read_incomplete(*copies: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(*copies), SHIPPED_LIBRARY)


def list_leftovers(*copies: MadeInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(*copies).leftovers]


def read_pages[Status: ParseResult](status: type[Status], invoice: MadeInvoice, order: str) -> Status:
    """Reads some pages of a document, by their numbers in the file such as "134", and expects a status."""
    return parse_as(status, make_pages(invoice, *map(int, order)), SHIPPED_LIBRARY)
