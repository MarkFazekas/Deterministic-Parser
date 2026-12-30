"""Tests of Invoice / Innvoice: the title, the number, the row of dates and the pages."""

import pytest
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, parse_pdf
from innvoice import (
    BOTH,
    FOREIGN,
    PLAIN,
    PROFORMA,
    find_messages,
    list_items,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    with_many_items,
)
from made_innvoice import MadeInvoice, make_invoice, split

HIDDEN = "Powered by TCPDF (www.tcpdf.org)"


def test_unknown_labels() -> None:
    """The place and the sums give the same data, but nobody knows what the title and the notes mean."""
    known, foreign = read_fields(PLAIN), read_fields(FOREIGN)
    for name in ("title", "notes"):
        assert known.pop(name) != foreign.pop(name)
    for name in ("kind", "proforma_number", "is_paid"):
        known.pop(name)

    assert foreign == known
    assert not list_warnings(FOREIGN)
    labels = {warning.label for warning in read_complete(FOREIGN).warnings}
    assert {"invoice number", "supply date", "due date", "VAT rate", "amount payable"} <= labels


@BOTH
def test_order_of_text(invoice: MadeInvoice) -> None:
    assert read_complete(vary(invoice, is_reversed=True)) == read_complete(invoice)


def test_proforma() -> None:
    fields = read_fields(PROFORMA)

    assert (fields["kind"], fields["proforma_number"]) == ("proforma", "730000473")
    assert "supply_date" not in fields
    assert not list_warnings(PROFORMA)


@pytest.mark.parametrize("title", ["INVOICE", "CREDIT|NOTE", "CANCELLED|INVOICE"])
@BOTH
def test_unknown_title(invoice: MadeInvoice, title: str) -> None:
    answer = read_complete(vary(invoice, title=split(title)))

    assert answer.data.model_dump()["kind"] is None
    assert find_messages(answer, "unknown_kind")


@pytest.mark.parametrize("title", ["INVOICE|7", "DATE:", "Payable"])
@BOTH
def test_title_that_is_none(invoice: MadeInvoice, title: str) -> None:
    lines = split(title)
    leftovers = list_leftovers(vary(invoice, title=lines))

    assert set(lines) <= set(leftovers)


@pytest.mark.parametrize("number", ["2031/000473 8", "2031/000473 Paid", "2031.05.08.", "Paid"])
@BOTH
def test_unusual_number(invoice: MadeInvoice, number: str) -> None:
    leftovers = list_leftovers(vary(invoice, number=number, foot_number=number))

    assert leftovers == [number, number]


@pytest.mark.parametrize("number", ["x2031/000473", "2031/000473x", "2031/000PAID473", "2031/000473A"])
@BOTH
def test_text_that_touches_number(invoice: MadeInvoice, number: str) -> None:
    """At one of the two places it makes them differ, and at both the form shows it."""
    both = vary(invoice, number=number, foot_number=number)

    assert number in list_leftovers(vary(invoice, number=number))
    assert number in list_leftovers(vary(invoice, foot_number=number))
    assert list_warnings(both) == ["unusual_number"]


@pytest.mark.parametrize("number", ["ABC-2031/00012", "2031/1", "E-2031-17"])
@BOTH
def test_number_of_another_issuer(invoice: MadeInvoice, number: str) -> None:
    changed = vary(invoice, number=number, foot_number=number)

    assert read_fields(changed)["invoice_number"] == number
    assert not list_warnings(changed)


@BOTH
def test_number_at_bottom(invoice: MadeInvoice) -> None:
    assert list_leftovers(vary(invoice, foot_number="2031/000474")) == ["2031/000473", "2031/000474"]
    assert list_leftovers(vary(invoice, foot_number="")) == ["2031/000473"]
    assert "invoice_number" not in read_fields(vary(invoice, number="", foot_number=""))


@pytest.mark.parametrize("count", range(8, 40))
@BOTH
def test_growing_table(invoice: MadeInvoice, count: int) -> None:
    """The page break moves through the whole document."""
    long = with_many_items(invoice, count)

    assert list_items(long) == [item.names[0] for item in long.items]
    assert read_fields(long)["total"] == str(120 * count)


@pytest.mark.parametrize("pages", ["1", "2", "12"])
@BOTH
def test_missing_table_header(invoice: MadeInvoice, pages: str) -> None:
    """A row can be lost together with the header, so each page with rows and no header causes a warning."""
    numbers = tuple(map(int, pages))
    long = with_many_items(invoice, 25)
    answer = read_complete(vary(long, pages_without_header=numbers))

    warnings = [warning for warning in answer.warnings if warning.code == "part_missing"]
    assert [warning.page for warning in warnings] == list(numbers)
    assert not find_messages(read_complete(long), "part_missing")


@BOTH
def test_page_without_items(invoice: MadeInvoice) -> None:
    """A page that has only the summary has no header, and that is usual."""
    long = with_many_items(invoice, 13)
    pages = read_complete(long).variable_texts[-1]

    assert pages.text == "1/2\n2/2"
    assert not find_messages(read_complete(long), "part_missing")


@pytest.mark.parametrize("order", ["1", "12", "13", "1123", "1223", "1233", "132"])
@BOTH
def test_wrong_pages(invoice: MadeInvoice, order: str) -> None:
    """A page is missing, repeated or at the place of another one."""
    pdf = make_invoice(with_many_items(invoice, 45), *map(int, order))

    assert isinstance(parse_pdf(pdf, SHIPPED_LIBRARY), Incomplete)


def test_page_without_foot() -> None:
    last = make_invoice(vary(PLAIN, page_number=""))
    second = make_invoice(with_many_items(PLAIN, 45), 2, 1, 3)

    assert not isinstance(parse_pdf(last, SHIPPED_LIBRARY), Complete)
    assert not isinstance(parse_pdf(second, SHIPPED_LIBRARY), Complete)


@BOTH
def test_program(invoice: MadeInvoice) -> None:
    """The sentence at the bottom is no data, and a stamp there comes back with a warning."""
    without = read_complete(vary(invoice, program=""))

    assert only(without.variable_texts).name == "page_numbers"
    assert list_warnings(vary(invoice, program="CANCELLED")) == ["unknown_message"]


@BOTH
def test_hidden_sentence(invoice: MadeInvoice) -> None:
    """The program hides the same sentence in every file, so a warning about it would tell nothing."""
    hidden = read_complete(vary(invoice, hidden=HIDDEN))
    other = read_complete(vary(invoice, hidden="Total: 7 Ft"))

    assert hidden.data == read_complete(invoice).data
    assert hidden.variable_texts[0].text == HIDDEN
    assert not find_messages(hidden, "invisible_text")
    assert other.data == hidden.data
    assert find_messages(other, "invisible_text")
