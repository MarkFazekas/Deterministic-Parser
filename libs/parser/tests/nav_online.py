"""Reads made-up invoices for the tests of Invoice / Nav Online."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any, cast

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_online_invoices import MadeInvoice, make_invoice

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    Changes = Mapping[int, object]

PLAIN = MadeInvoice()
# The same invoice with labels that the schema does not know, so that it counts as one in another language.
FOREIGN = MadeInvoice(
    title="BILL",
    numbers=("Mark: ZQ-2031-6",),
    seller=("Vendor: Maple Test Pottery", "Sampleland 00008 Nowhere, 8 Invented Lane"),
    seller_rows=(
        "Fiscal code: 00000081-0-00",
        "Guild entry: 00008173",
        "Money goes to: 00000000-00000081-00000000",
    ),
    status="Potters' guild",
    buyer=("Client: Sam Placeholder", "31 Pretend Road", "Sample City"),
    buyer_rows=("Fiscal code: 00000313-0-00",),
    terms=("Settled with: card", "Handed over: 2031.05.06.", "Written: 2031.05.08.", "Settle until: 2031.05.21."),
    currency="Coin: HUF",
    header=(
        ("Thing",),
        ("Count",),
        ("Counted", "in"),
        ("One", "costs /", "Costs /", "Base"),
        ("Levy %",),
        ("Levy",),
        ("Without", "levy"),
        ("Sum /", "Sum", "with levy"),
    ),
    summary="All in all:",
    net=("All without levy", "4 580,00 HUF"),
    heading="Levy by its share",
    vat=("All levy", "750,00 HUF"),
    gross=("All with levy", "5 330,00 HUF"),
    payable=("Left to settle:", "5 330,00 HUF"),
    program="Written by: Sample Program",
    page_number="Sheet: {page}/{count}",
)


BOTH = pytest.mark.parametrize("invoice", [PLAIN, FOREIGN])
TOTALS = ("net", "vat", "gross", "payable")


def drop[Part](parts: Iterable[Part], place: int) -> tuple[Part, ...]:
    """Leaves one part out."""
    changed = list(parts)
    changed.pop(place)
    return tuple(changed)


def change[Parts: tuple[Any, ...]](parts: Parts, changes: Changes) -> Parts:
    """Puts other parts at some places."""
    changed = list(parts)
    for place, part in changes.items():
        changed[place] = part
    return cast("Parts", tuple(changed))


def vary(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain invoice."""
    return replace(PLAIN, **changes)


def vary_foreign(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the invoice with unknown labels."""
    return replace(FOREIGN, **changes)


def vary_from(invoice: MadeInvoice, **changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of any invoice."""
    return replace(invoice, **changes)


def with_total(invoice: MadeInvoice, name: str, amount: str) -> MadeInvoice:
    """Changes the amount of a total, but not its label."""
    label, _ = getattr(invoice, name)
    return vary_from(invoice, **{name: (label, amount)})


def with_totals(invoice: MadeInvoice, *amounts: str) -> MadeInvoice:
    """Changes the net total, the VAT total, the gross total and the amount payable."""
    for name, amount in zip(TOTALS, amounts, strict=True):
        invoice = with_total(invoice, name, amount)
    return invoice


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeInvoice) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def read_incomplete(invoice: MadeInvoice) -> Incomplete:
    return parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    return [leftover.text for leftover in read_incomplete(invoice).leftovers]


def join_leftovers(invoice: MadeInvoice) -> str:
    return " ".join(list_leftovers(invoice))
