"""Tests of Invoice / TenSoft: the row of the payment method, the dates and the number."""

from typing import TYPE_CHECKING

import pytest
from tensoft import BOTH, FOREIGN, PLAIN, change, list_leftovers, list_warnings, read_fields, vary, with_term

if TYPE_CHECKING:
    from made_tensoft import MadeInvoice

NUMBER = 5


def test_dates() -> None:
    fields = read_fields(PLAIN)
    names = ("supply_date", "due_date", "issue_date", "accounting_supply_date")

    assert [fields[name] for name in names] == ["2031-05-06", "2031-05-21", "2031-05-08", "2031-05-07"]
    assert fields["invoice_number"] == "473/2031"


@pytest.mark.parametrize("place", range(6))
def test_unknown_term(place: int) -> None:
    """If the other labels are known, an unknown one means something else."""
    changed = vary(term_labels=change(PLAIN.term_labels, {place: "Shipping"}))

    assert list_leftovers(changed) == ["Shipping", PLAIN.terms[place]]


@pytest.mark.parametrize("places", ["12", "34", "25"])
def test_exchanged_terms(places: str) -> None:
    first, second = map(int, places)
    labels = PLAIN.term_labels
    exchanged = {first: labels[second], second: labels[first]}
    leftovers = list_leftovers(vary(term_labels=change(labels, exchanged)))

    terms = {PLAIN.terms[first], PLAIN.terms[second]}
    assert set(leftovers) == terms.union(exchanged.values())


def test_same_unknown_label_twice() -> None:
    labels = change(FOREIGN.term_labels, {4: FOREIGN.term_labels[1]})

    assert list_leftovers(vary(FOREIGN, term_labels=labels)) == ["Handed over", "2031.05.07"]


@pytest.mark.parametrize("label", ["Invoice number", "INVOICE DUE", "Written 7"])
def test_foreign_label_that_is_none(label: str) -> None:
    """One known label makes the language known, and a digit is in no label."""
    labels = change(FOREIGN.term_labels, {3: label})

    assert label in list_leftovers(vary(FOREIGN, term_labels=labels))


@pytest.mark.parametrize(
    "printed", ["2031.13.06", "2031.05.06.", "06.05.2031", "2031.05.06 7", "2031.05.067", "Paid", "17"]
)
@pytest.mark.parametrize("place", range(1, 5))
@BOTH
def test_unusual_date(invoice: MadeInvoice, place: int, printed: str) -> None:
    assert list_leftovers(with_term(invoice, place, printed)) == [printed]


@pytest.mark.parametrize("printed", ["Paid", "473/2031 Paid", "473/2031 8", "2031.05.08", "473 / 2031"])
@BOTH
def test_unusual_number(invoice: MadeInvoice, printed: str) -> None:
    assert list_leftovers(with_term(invoice, NUMBER, printed)) == [printed]


@pytest.mark.parametrize("printed", ["x473/2031", "473PAID/2031", "473/2031x", "473/20317", "KITE-2031-07"])
@BOTH
def test_number_in_another_form(invoice: MadeInvoice, printed: str) -> None:
    changed = with_term(invoice, NUMBER, printed)

    assert read_fields(changed)["invoice_number"] == printed
    assert list_warnings(changed) == ["unusual_number"]


@BOTH
def test_broken_number(invoice: MadeInvoice) -> None:
    """A long number is broken inside, and a text below a short one is another text."""
    broken = with_term(invoice, NUMBER, "LANTERN/EAST/203\n1/000008671-B")
    beside = with_term(invoice, NUMBER, "473/2031\n88")

    assert read_fields(broken)["invoice_number"] == "LANTERN/EAST/2031/000008671-B"
    assert list_leftovers(beside) == ["473/2031", "88"]


@pytest.mark.parametrize("method", ["Transfer within 30 days", "Cash", "Two instalments by\ncard", "Credit card"])
@BOTH
def test_payment_method(invoice: MadeInvoice, method: str) -> None:
    changed = with_term(invoice, 0, method)

    assert read_fields(changed)["payment_method"] == method
    assert not list_warnings(changed)


@pytest.mark.parametrize("method", ["Already paid", "CREDIT NOTE", "Refunded"])
@BOTH
def test_state_as_payment_method(invoice: MadeInvoice, method: str) -> None:
    assert list_warnings(with_term(invoice, 0, method)) == ["unknown_message"]


@pytest.mark.parametrize("method", ["2031.05.08", "Card 7", "Card: 7", "Invoice due", "12.50", "Card\nPaid"])
@BOTH
def test_value_that_is_no_payment_method(invoice: MadeInvoice, method: str) -> None:
    assert list_leftovers(with_term(invoice, 0, method)) == method.split("\n")


@pytest.mark.parametrize("place", range(6))
@BOTH
def test_empty_term(invoice: MadeInvoice, place: int) -> None:
    """Each value stays below its own label."""
    names = ("payment_method", "supply_date", "due_date", "issue_date", "accounting_supply_date", "invoice_number")
    fields = read_fields(invoice)
    fields.pop(names[place])
    empty = with_term(invoice, place, "")

    assert read_fields(empty) == fields
    assert list_warnings(empty) == ["part_missing"]
