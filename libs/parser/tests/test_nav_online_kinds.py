"""Tests of the title of Invoice / Nav Online, which alone tells the kind of the document, and of the numbers."""

from typing import TYPE_CHECKING

import pytest
from nav_online import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    vary_foreign,
    vary_from,
    with_totals,
)

if TYPE_CHECKING:
    from made_online_invoices import MadeInvoice

CREDIT = "CANCELLATION INVOICE"
NUMBER = "Number: ZQ-2031-6"
ORIGINAL = "Cancelled invoice: ZQ-2031-2"
OTHER_ORIGINAL = "Undoes: ZQ-2031-2"


NEGATIVE_JUG = ("-3,00", "pcs", "1 250,00", "20%", "-750,00", "-3 750,00", "-4 500,00")
NEGATIVE_VASE = ("-1,00", "pcs", "830,00", "MGN", "0,00", "-830,00", "-830,00")


def negate(invoice: MadeInvoice) -> MadeInvoice:
    """Makes all amounts negative but the unit prices, as a credit note prints them."""
    jug, vase = invoice.items
    items = (jug._replace(cells=NEGATIVE_JUG), vase._replace(cells=NEGATIVE_VASE))
    groups = change(invoice.groups, {0: ("20%", "-750,00 HUF")})
    changed = vary_from(invoice, items=items, groups=groups)
    return with_totals(changed, "-4 580,00 HUF", "-750,00 HUF", "-5 330,00 HUF", "-5 330,00 HUF")


def test_credit_note() -> None:
    credit = vary_from(negate(PLAIN), title=CREDIT, numbers=(ORIGINAL, NUMBER))
    fields = read_fields(credit)

    assert not list_warnings(credit)
    assert (fields["title"], fields["kind"]) == (CREDIT, "credit note")
    assert fields["other_document_number"] == "ZQ-2031-2"
    assert (fields["invoice_number"], fields["total"]) == ("ZQ-2031-6", "-5330.00")


@pytest.mark.parametrize(
    ("changes", "found"),
    [
        ({"title": CREDIT, "numbers": (ORIGINAL, NUMBER)}, "the total is 5330.00"),
        ({"title": CREDIT}, "it has no number of an original invoice"),
        ({"numbers": (ORIGINAL, NUMBER)}, "it has the number of an original invoice"),
    ],
)
def test_contradiction_of_the_title(changes: dict[str, object], found: str) -> None:
    messages = [warning.message for warning in read_complete(vary(**changes)).warnings]

    assert found in " ".join(messages)


def test_negative_invoice_is_still_an_invoice() -> None:
    assert read_fields(negate(PLAIN))["kind"] == "invoice"
    assert list_warnings(negate(PLAIN)) == ["contradictory_kind"]


@BOTH
@pytest.mark.parametrize("title", ["CREDIT NOTE", "PROFORMA", "INVOICES"])
def test_kind_is_empty_with_an_unknown_title(invoice: MadeInvoice, title: str) -> None:
    fields = read_fields(vary_from(invoice, title=title))

    assert fields["title"] == title
    assert "kind" not in fields
    assert "unknown_kind" in list_warnings(vary_from(invoice, title=title))


def test_word_behind_the_title_makes_it_unknown() -> None:
    assert "kind" not in read_fields(vary(title="INVOICE Paid"))


def test_negative_amounts_do_not_tell_the_kind() -> None:
    credit = vary_from(negate(FOREIGN), numbers=(OTHER_ORIGINAL, *FOREIGN.numbers))
    fields = read_fields(credit)

    assert fields["other_document_number"] == "ZQ-2031-2"
    assert "kind" not in fields


def test_unknown_label_of_a_second_number() -> None:
    """It could be that of an order."""
    invoice = vary_foreign(numbers=(OTHER_ORIGINAL, *FOREIGN.numbers))

    assert list_leftovers(invoice) == [OTHER_ORIGINAL]


@BOTH
@pytest.mark.parametrize("title", ["Seller", "Amount payable:", "INVOICE 5", "INVOICE: Paid"])
def test_unclear_title_is_a_leftover(invoice: MadeInvoice, title: str) -> None:
    assert title in list_leftovers(vary_from(invoice, title=title))


@BOTH
def test_three_numbers_are_leftovers(invoice: MadeInvoice) -> None:
    numbers = (ORIGINAL, "Order: 81", *invoice.numbers)

    leftovers = list_leftovers(vary_from(invoice, numbers=numbers))

    assert set(numbers) <= set(leftovers)


@BOTH
@pytest.mark.parametrize("printed", ["Paid", "81 73", "ZQ-6 Paid", "2031.05.06.", "ZQ:6"])
def test_unclear_number_is_a_leftover(invoice: MadeInvoice, printed: str) -> None:
    number = invoice.numbers[0].replace("ZQ-2031-6", printed)

    assert list_leftovers(vary_from(invoice, numbers=(number,))) == [number]


@pytest.mark.parametrize("label", ["Mark:", "Order number:"])
def test_other_label_of_the_number_is_a_leftover(label: str) -> None:
    number = f"{label} ZQ-2031-6"

    assert list_leftovers(vary(numbers=(number,))) == [number]
