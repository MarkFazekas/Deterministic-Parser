"""Tests of Invoice / Innvoice: the row with the payment method and the dates."""

import pytest
from innvoice import (
    BOTH,
    PLAIN,
    PROFORMA,
    change,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    with_stray,
    with_terms,
)
from made_innvoice import MadeInvoice, split


def test_title_against_dates() -> None:
    """Only an invoice has a third date."""
    labels = change(PLAIN.term_labels, {2: ""})
    invoice = with_terms(vary(PLAIN, term_labels=labels), {2: ""})

    assert list_warnings(invoice) == ["contradictory_kind"]
    contradiction = list_warnings(vary(title=PROFORMA.title, notes=()))
    assert contradiction == ["contradictory_kind"]


@BOTH
def test_date_without_label(invoice: MadeInvoice) -> None:
    """The date of a missing label never becomes that of another one."""
    unlabelled = vary(invoice, term_labels=change(invoice.term_labels, {2: ""}))
    moved = with_terms(unlabelled, {2: invoice.terms[3], 3: ""})

    assert list_leftovers(unlabelled) == ["2031.05.06."]
    assert list_leftovers(moved) == ["2031.05.21."]


@BOTH
def test_missing_date(invoice: MadeInvoice) -> None:
    fields = read_fields(with_terms(invoice, {2: ""}))

    assert "supply_date" not in fields
    assert (fields["issue_date"], fields["due_date"]) == ("2031-05-08", "2031-05-21")


@BOTH
def test_missing_lines(invoice: MadeInvoice) -> None:
    """Labels without values are empty fields, but without labels nobody knows what the values are."""
    nothing = split("|||")
    fields = read_fields(vary(invoice, terms=nothing))

    assert not {"payment_method", "issue_date", "supply_date", "due_date"} & fields.keys()
    leftovers = list_leftovers(vary(invoice, term_labels=nothing))
    assert {"2031.05.08.", "2031.05.21."} <= set(leftovers)


def test_exchanged_date_labels() -> None:
    method, issued, supplied, due = PLAIN.term_labels
    leftovers = list_leftovers(vary(term_labels=(method, supplied, issued, due)))

    assert set(leftovers) == {issued, supplied, "2031.05.08.", "2031.05.06."}


@pytest.mark.parametrize("date", ["2031.13.06.", "2031.05.06. 7", "2031.05.06", "06.05.2031.", "2031-05-06", "Paid"])
@BOTH
def test_unusual_date(invoice: MadeInvoice, date: str) -> None:
    assert list_leftovers(with_terms(invoice, {2: date})) == [date]


@pytest.mark.parametrize("method", ["Payment due", "2031.05.21.", "card 7", "Total: card"])
@BOTH
def test_unusual_payment_method(invoice: MadeInvoice, method: str) -> None:
    assert list_leftovers(with_terms(invoice, {0: method})) == [method]


@BOTH
def test_payment_method(invoice: MadeInvoice) -> None:
    settled = with_terms(invoice, {0: "already paid"})
    broken = with_stray(invoice, 55.4, 290.4, "in advance")

    assert list_warnings(settled) == ["unknown_message"]
    assert set(list_leftovers(broken)) >= {"bank transfer", "in advance"}
