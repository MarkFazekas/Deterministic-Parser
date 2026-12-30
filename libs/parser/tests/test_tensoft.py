"""Tests of Invoice / TenSoft: the title, the pages and the languages."""

from typing import TYPE_CHECKING

import pytest
from checks import list_words, only
from deterministic_parser import SHIPPED_LIBRARY, Complete, parse_pdf
from deterministic_parser.schemas.invoice.tensoft.v0001.labels import SENTENCE_LABELS
from made_tensoft import BUYER, LEFT, MadeInvoice, make_invoice
from tensoft import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    find_messages,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    with_many_items,
    with_stray,
    with_term,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Label

STAMPS = ("CANCELLED", "This invoice is void", "Invoice cancelled")
# The pages of a document of three that are there.
ORDERS = ("1", "12", "13", "1123", "1223", "1233", "23", "213")
# On, beside and between the lines of the layout.
BASELINES = (
    *(30, 51.2, 65.9, 75, 105, 160),
    *(194, 209.6, 229, 246, 290, 340),
    *(480, 600, 813.5),
)


def test_unknown_labels() -> None:
    """The place and the sums give the same data, but nobody knows what the title means."""
    known, foreign = read_fields(PLAIN), read_fields(FOREIGN)
    assert known.pop("title") != foreign.pop("title")
    known.pop("kind")

    assert foreign == known
    assert not list_warnings(FOREIGN)
    labels = {warning.label for warning in read_complete(FOREIGN).warnings}
    assert {"seller", "supply date", "invoice number", "VAT rate", "amount payable"} <= labels


@BOTH
def test_order_of_text(invoice: MadeInvoice) -> None:
    """Labels and values belong together by their places, and spaces in front of a number change nothing."""
    plain = read_complete(invoice)

    assert read_complete(vary(invoice, is_reversed=True)) == plain
    assert read_complete(vary(invoice, is_padded=False)).data == plain.data


@pytest.mark.parametrize("title", ["CREDIT NOTE", "CANCELLED INVOICE", "PROFORMA"])
@BOTH
def test_unknown_title(invoice: MadeInvoice, title: str) -> None:
    answer = read_complete(vary(invoice, title=title))

    assert answer.data.model_dump()["kind"] is None
    assert find_messages(answer, "unknown_kind")


@pytest.mark.parametrize("title", ["INVOICE 7", "DATE:", "Unit"])
@BOTH
def test_title_that_is_none(invoice: MadeInvoice, title: str) -> None:
    assert title in list_leftovers(vary(invoice, title=title))


@pytest.mark.parametrize("count", range(18, 34))
@BOTH
def test_growing_table(invoice: MadeInvoice, count: int) -> None:
    """The page break moves through the whole document."""
    fields = read_fields(with_many_items(invoice, count))

    names = [item["name"] for item in fields["items"]]
    assert len(names) == count
    assert names[-1] == f"Kite number {count}"
    assert fields["total"] == f"{120 * count}.00"


@pytest.mark.parametrize("order", ORDERS)
@BOTH
def test_wrong_pages(invoice: MadeInvoice, order: str) -> None:
    """A page is missing, repeated or at the place of another one."""
    pages = make_invoice(with_many_items(invoice, 65), *map(int, order))
    answer = parse_pdf(pages, SHIPPED_LIBRARY)

    assert not isinstance(answer, Complete) or find_messages(answer, "amounts_do_not_add_up")


@pytest.mark.parametrize("place", [0, 1, 5])
def test_other_values_on_next_page(place: int) -> None:
    """The next page repeats the row of the dates, so another value there is of another document."""
    other = with_term(PLAIN, place, "2031.07.07")
    changed = vary(with_many_items(PLAIN, 40), later_terms=other.terms)

    assert "2031.07.07" in list_leftovers(changed)


@BOTH
def test_program_note(invoice: MadeInvoice) -> None:
    """The sentence at the bottom is no data, and a stamp there comes back with a warning."""
    many = with_many_items(invoice, 40)
    long = read_complete(vary(many, foot=("Kites are made", "by this program")))

    assert not read_complete(vary(invoice, foot=())).variable_texts
    assert only(long.variable_texts).text == "Kites are made\nby this program"
    assert list_warnings(vary(invoice, foot=("This invoice is void",))) == ["unknown_message"]


def test_page_without_header() -> None:
    """Only a page with a title and a row of dates is of this layout."""
    labels = change(PLAIN.term_labels, {1: ""})
    without_label = make_invoice(vary(term_labels=labels))
    without_title = make_invoice(vary(title=""))

    assert not isinstance(parse_pdf(without_label, SHIPPED_LIBRARY), Complete)
    assert not isinstance(parse_pdf(without_title, SHIPPED_LIBRARY), Complete)


@pytest.mark.parametrize("stamp", STAMPS)
@pytest.mark.parametrize("field", ["seller_names", "buyer_names", "seller_address", "buyer_address", "note"])
@BOTH
def test_state_of_document(invoice: MadeInvoice, field: str, stamp: str) -> None:
    changed = vary(invoice, **{field: (stamp,)})

    assert list_warnings(changed) == ["unknown_message"]


@pytest.mark.parametrize("line", ["Second line of the note", "", "Thank you for flying with us"])
@BOTH
def test_note(invoice: MadeInvoice, line: str) -> None:
    note = ("First line of the note", line, "Third line")

    printed = [text for text in note if text]
    fields = read_fields(vary(invoice, note=note))
    assert fields["note"].splitlines() == printed


@pytest.mark.parametrize(
    "line",
    [
        "Payable: 7.00 Ft",
        "Invoice due 2031.07.07",
        "The invoice number: 88",
        "Amount Payable: 7",
        "Payable 5000",
        "Gross invoice value 5371",
    ],
)
def test_label_in_note(line: str) -> None:
    assert line in list_leftovers(vary(note=("Thank you", line)))


@pytest.mark.parametrize("label", SENTENCE_LABELS)
@BOTH
def test_words_of_a_label_in_a_note(invoice: MadeInvoice, label: Label) -> None:
    """The issuer can write them in a sentence, in any language. A digit that touches them does not hide them."""
    for words in list_words(label):
        lines = (f"Please see the {words} above.", f"{words} by agreement: Sam", f"Use {words}17/2031, please.")
        changed = vary(invoice, note=lines)

        assert read_fields(changed)["note"] == "\n".join(lines)
        assert list_warnings(changed) == ["labelled_line_in_text" for _ in lines]


@BOTH
def test_currency_in_note(invoice: MadeInvoice) -> None:
    assert not list_warnings(vary(invoice, note=("That is 5,371.50 Ft",)))
    assert list_warnings(vary(invoice, note=("That is 13.50 €",))) == ["other_currency"]


@pytest.mark.parametrize("left", [LEFT, 200, BUYER, 480])
@pytest.mark.parametrize("baseline", BASELINES)
@BOTH
def test_stray_text(invoice: MadeInvoice, left: float, baseline: float) -> None:
    """It is never silent, wherever it stands: on a label it makes the layout unknown, and elsewhere it is left over."""
    document = make_invoice(with_stray(invoice, left, baseline, "Paid"))
    answer = parse_pdf(document, SHIPPED_LIBRARY)

    assert not isinstance(answer, Complete)
