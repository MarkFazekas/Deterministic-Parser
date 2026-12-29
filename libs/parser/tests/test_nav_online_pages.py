"""Tests of the pages of Invoice / Nav Online, and of texts that belong to no part of it."""

from decimal import Decimal
from io import BytesIO
from typing import TYPE_CHECKING

import pytest
from checks import only, parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, parse_pdf
from made_online_invoices import MadeItem, make_invoice
from nav_online import BOTH, PLAIN, list_leftovers, read_complete, read_fields, vary, vary_from, with_totals
from pypdf import PdfReader, PdfWriter

if TYPE_CHECKING:
    from made_online_invoices import ExtraText, Lines, MadeInvoice

RATE = Decimal("0.2")


def with_items(invoice: MadeInvoice, count: int, details: Lines = ("Shelf",)) -> MadeInvoice:
    """Makes an invoice with a number of items whose prices are 1, 2, 3 and so on."""
    prices = range(1, count + 1)
    items = tuple(_make_item(price, details) for price in prices)
    net = Decimal(sum(prices))
    vat = f"{_write(net * RATE)} HUF"
    gross = f"{_write(net + net * RATE)} HUF"
    changed = vary_from(invoice, items=items, groups=(("20%", vat),))
    return with_totals(changed, f"{_write(net)} HUF", vat, gross, gross)


@BOTH
@pytest.mark.parametrize("details", [(), ("Shelf",)])
# With so many items, the page break is right before the summary, or between two items.
@pytest.mark.parametrize("count", [7, 8, 11, 12, 22, 23, 33])
def test_page_break_anywhere(invoice: MadeInvoice, count: int, details: Lines) -> None:
    items = read_fields(with_items(invoice, count, details))["items"]
    prices = [item["unit_price"] for item in items]

    assert prices == [f"{number + 1}.00" for number in range(count)]


@BOTH
@pytest.mark.parametrize("order", ["0", "012", "023", "00123", "01123", "01233", "0213"])
def test_lost_doubled_or_swapped_pages(invoice: MadeInvoice, order: str) -> None:
    pdf = _arrange(make_invoice(with_items(invoice, 40)), order)

    assert parse_as(Incomplete, pdf, SHIPPED_LIBRARY).leftovers


@BOTH
@pytest.mark.parametrize("printed", ["2/{count}", "{page}/2", "{page}", "Paid"])
def test_wrong_page_number(invoice: MadeInvoice, printed: str) -> None:
    page_number = invoice.page_number.replace("{page}/{count}", printed)
    pdf = make_invoice(vary_from(invoice, page_number=page_number))

    assert not isinstance(parse_pdf(pdf, SHIPPED_LIBRARY), Complete)


def test_other_title_on_the_second_page_is_a_leftover() -> None:
    other = with_items(vary(title="PROFORMA"), 12)
    # The first page of the one and the second page of the other.
    pdf = _join(make_invoice(with_items(PLAIN, 12)), make_invoice(other))
    leftovers = parse_as(Incomplete, _arrange(pdf, "03"), SHIPPED_LIBRARY).leftovers

    assert leftovers[0].text == "PROFORMA"


def test_program_is_read_once() -> None:
    program = only(read_complete(with_items(PLAIN, 40)).variable_texts)

    assert program.text == "Sample Program"


@pytest.mark.parametrize("program", ["Paid", "Written by: Sample Program", "Issued on: 2031.05.08."])
def test_other_text_in_the_last_line_is_a_leftover(program: str) -> None:
    assert list_leftovers(vary(program=program)) == [program]


@BOTH
@pytest.mark.parametrize(
    "extra",
    [
        (1, 24, 24, "Paid"),
        (1, 551, 11.95, "Paid"),
        (1, 480, 23.95, "Paid"),
        (1, 216, 86.95, "Paid"),
        (1, 146.7, 295.5, "7"),
        (1, 300, 390, "7"),
        (1, 540, 560, "Paid"),
        (1, 24, 800, "Paid"),
        (2, 24, 24, "Paid"),
        (2, 25.5, 48, "Paid"),
        (2, 25.5, 785, "Paid"),
        (2, 146.7, 109, "7"),
    ],
)
def test_text_at_another_place_is_a_leftover(invoice: MadeInvoice, extra: ExtraText) -> None:
    changed = vary_from(with_items(invoice, 25), extra=(extra,))

    assert extra[-1] in list_leftovers(changed)


def _make_item(number: int, details: Lines) -> MadeItem:
    net = Decimal(number)
    vat = net * RATE
    price = _write(net)
    amounts = (_write(vat), price, _write(net + vat))
    return MadeItem(("Clay jug",), ("1,00", "pcs", price, "20%", *amounts), details)


def _write(amount: Decimal) -> str:
    return f"{amount:,.2f}".replace(",", " ").replace(".", ",")


def _join(*pdfs: bytes) -> bytes:
    writer = PdfWriter()
    for pdf in pdfs:
        writer.append(BytesIO(pdf))
    return _save(writer)


def _arrange(pdf: bytes, order: str) -> bytes:
    pages = PdfReader(BytesIO(pdf)).pages
    writer = PdfWriter()
    for number in map(int, order):
        writer.add_page(pages[number])
    return _save(writer)


def _save(writer: PdfWriter) -> bytes:
    changed = BytesIO()
    writer.write(changed)
    return changed.getvalue()
