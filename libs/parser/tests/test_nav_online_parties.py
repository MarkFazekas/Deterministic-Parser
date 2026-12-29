"""Tests of the seller, the buyer and the terms of Invoice / Nav Online."""

from typing import TYPE_CHECKING

import pytest
from nav_online import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    join_leftovers,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    vary_foreign,
    vary_from,
)

if TYPE_CHECKING:
    from made_online_invoices import MadeInvoice


def with_term(invoice: MadeInvoice, place: int, printed: str) -> MadeInvoice:
    """Changes what stands behind a label."""
    label, _, _ = invoice.terms[place].partition(":")
    terms = change(invoice.terms, {place: f"{label}: {printed}"})
    return vary_from(invoice, terms=terms)


@BOTH
@pytest.mark.parametrize(
    "printed",
    ["05.06.2031.", "2031.02.30.", "2031.13.06.", "2031.05.06", "2031-05-06", "2031.05.06. 7", "Paid"],
)
def test_unclear_date_is_a_leftover(invoice: MadeInvoice, printed: str) -> None:
    changed = with_term(invoice, 1, printed)

    assert list_leftovers(changed) == [changed.terms[1]]


@BOTH
@pytest.mark.parametrize("printed", ["2031.05.06.", "5 330,00", "card 5", "card Due: x"])
def test_unclear_payment_method_is_a_leftover(invoice: MadeInvoice, printed: str) -> None:
    changed = with_term(invoice, 0, printed)

    assert changed.terms[0] in list_leftovers(changed)


@pytest.mark.parametrize("place", range(4))
def test_one_unknown_label_among_known_ones(place: int) -> None:
    _, _, printed = PLAIN.terms[place].partition(": ")
    term = f"Other words: {printed}"
    invoice = vary(terms=change(PLAIN.terms, {place: term}))

    assert term in list_leftovers(invoice)


def test_known_labels_in_another_order_are_leftovers() -> None:
    payment, supplied, issued, due = PLAIN.terms

    assert supplied in list_leftovers(vary(terms=(payment, issued, supplied, due)))


@BOTH
def test_due_date_before_the_issue_date(invoice: MadeInvoice) -> None:
    changed = with_term(invoice, 3, "2031.05.01.")

    assert read_fields(changed)["due_date"] == "2031-05-01"
    assert "dates_doubtful" in list_warnings(changed)


@BOTH
@pytest.mark.parametrize("printed", ["XQQ", "HUF Paid", "HUF 5", "huf"])
def test_unclear_currency_is_a_leftover(invoice: MadeInvoice, printed: str) -> None:
    currency = invoice.currency.replace("HUF", printed)

    assert currency in list_leftovers(vary_from(invoice, currency=currency))


@pytest.mark.parametrize("row", ["Paid", "Phone: 555", "Due date: 2031.05.06.", "Local tax number: 00000081-0-00"])
def test_other_row_of_the_seller_is_a_leftover(row: str) -> None:
    assert row in list_leftovers(vary(seller_rows=(*PLAIN.seller_rows, row)))
    assert row in list_leftovers(vary(seller_rows=(row, *PLAIN.seller_rows)))


@pytest.mark.parametrize("row", ["Phone: 555", "Fax: 00008174", "Union code: EX00000081"])
def test_other_number_with_unknown_labels(row: str) -> None:
    assert row in list_leftovers(vary_foreign(seller_rows=(*FOREIGN.seller_rows, row)))


def test_label_with_the_number_of_another_one() -> None:
    rows = ("Registration number: 00000081-0-00", "Local tax number: 00008173")

    assert list_leftovers(vary(seller_rows=rows)) == list(rows)


def test_one_unknown_label_for_two_numbers() -> None:
    rows = ("Fiscal code: 00000081-0-00", "Fiscal code: 00008173")

    assert rows[1] in list_leftovers(vary_foreign(seller_rows=rows))


@pytest.mark.parametrize(
    "rows",
    [("Local tax number:\nEX 81",), ("Local tax number:", "Paid"), ("Local tax number: 81 73",)],
)
def test_unclear_number_below_or_behind_a_label(rows: tuple[str, ...]) -> None:
    assert "Local tax number:" in join_leftovers(vary(seller_rows=rows))


@pytest.mark.parametrize("beside", ["Paid", "Phone: 555", "Registration number:"])
def test_other_text_beside_the_tax_number(beside: str) -> None:
    assert beside in join_leftovers(vary(beside=beside))


def test_other_text_beside_the_vat_number() -> None:
    rows = ("Local tax number: 00000081-0-00", "Paid", "Bank account no.:\n00000000-00000081-00000000")

    assert "Paid" in join_leftovers(vary(seller_rows=rows, vat_number=("Community VAT no.:", "EX00000081")))


@BOTH
@pytest.mark.parametrize("line", ["Buyer: Someone", "Pays by card, Issued on: 2031.05.07.", "Number: 5"])
def test_label_in_an_address_is_a_leftover(invoice: MadeInvoice, line: str) -> None:
    changed = vary_from(invoice, seller=(*invoice.seller, line))

    assert line in list_leftovers(changed)


@BOTH
def test_unknown_label_in_an_address(invoice: MadeInvoice) -> None:
    changed = vary_from(invoice, buyer=(*invoice.buyer, "Phone: 555"))

    assert read_fields(changed)["buyer"].endswith("Phone: 555")
    assert "labelled_line_in_text" in list_warnings(changed)


@BOTH
def test_long_addresses(invoice: MadeInvoice) -> None:
    more = ("Third floor", "Left door", "Sample County", "Sampleland")
    seller = invoice.seller + more
    buyer = invoice.buyer + more
    fields = read_fields(vary_from(invoice, seller=seller, buyer=buyer))

    assert fields["seller"].splitlines()[2:] == list(more)
    assert fields["buyer"].splitlines()[3:] == list(more)


def test_empty_line_in_an_address_is_not_cut_silently() -> None:
    name, address = PLAIN.seller

    assert address in list_leftovers(vary(seller=(name, "", address)))


@pytest.mark.parametrize("status", ["Phone: 555", "5", "Buyer: Someone"])
def test_unclear_line_below_the_numbers_is_a_leftover(status: str) -> None:
    assert list_leftovers(vary(status=status)) == [status]


def test_other_labels_of_the_parties() -> None:
    swapped = vary(seller=("Buyer: Maple", "Nowhere"), buyer=("Seller: Sam", "Nowhere"))

    assert list_leftovers(swapped) == ["Buyer:", "Seller:"]
    assert list_leftovers(vary(buyer=("Ship to: Sam Placeholder",))) == ["Ship to:"]
