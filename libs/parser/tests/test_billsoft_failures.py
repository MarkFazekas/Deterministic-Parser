"""Tests of Invoice / Billsoft: what is missing, misplaced or contradictory is never guessed."""

from typing import TYPE_CHECKING

import pytest
from billsoft import BOTH, PLAIN, change, find_messages, list_leftovers, read_complete, vary, with_cells
from deterministic_parser import SHIPPED_LIBRARY, Complete, parse_pdf
from made_billsoft import make_invoice

if TYPE_CHECKING:
    from made_billsoft import MadeInvoice


@pytest.mark.parametrize("part", ["title", "seller", "buyer", "payable", "page_number"])
@BOTH
def test_missing_part(invoice: MadeInvoice, part: str) -> None:
    changed = vary(invoice, **{part: ""})

    assert not isinstance(parse_pdf(make_invoice(changed), SHIPPED_LIBRARY), Complete)


@pytest.mark.parametrize("text", ["Copy", "Copy 3, issued in 2 copies"])
@BOTH
def test_impossible_copy(invoice: MadeInvoice, text: str) -> None:
    changed = vary(invoice, copies=(text,))

    assert not isinstance(parse_pdf(make_invoice(changed), SHIPPED_LIBRARY), Complete)


@pytest.mark.parametrize("title", ["Invoice 7", "Due date", "Total: 5"])
@BOTH
def test_title_with_something_else(invoice: MadeInvoice, title: str) -> None:
    assert title in list_leftovers(vary(invoice, title=title))


@pytest.mark.parametrize("words", ["say 4 880", "Four thousand"])
@BOTH
def test_total_in_other_words(invoice: MadeInvoice, words: str) -> None:
    assert words in list_leftovers(vary(invoice, words=words))


@BOTH
def test_closing_note_with_a_label(invoice: MadeInvoice) -> None:
    note = "Due date: 2031-06-21"

    assert note in list_leftovers(vary(invoice, closing=note))


@BOTH
def test_label_in_an_item(invoice: MadeInvoice) -> None:
    first, last = invoice.items
    note = "Total amount payable: 9 Ft"
    labelled = last._replace(notes=(note,))

    assert note in list_leftovers(vary(invoice, items=(first, labelled)))


def test_proforma_with_the_closing_note_of_an_invoice() -> None:
    note = "Based on proforma P-CK/2031-000009. This invoice needs no payment!"
    answer = read_complete(vary(title="Proforma", closing=note))

    assert find_messages(answer, "contradictory_kind")


def test_due_date_before_the_issue_date() -> None:
    cells = change(PLAIN.term_cells, {3: "2031-05-01"})

    assert find_messages(read_complete(vary(term_cells=cells)), "dates_doubtful")


def test_rate_that_the_summary_does_not_have() -> None:
    answer = read_complete(with_cells(PLAIN, {4: "10 %"}))

    assert find_messages(answer, "vat_rates_differ")
