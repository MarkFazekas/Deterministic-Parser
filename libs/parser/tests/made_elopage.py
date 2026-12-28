"""Makes invoices with the layout of elopage, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_pdfs import draw_text, make_pdf, move_down
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

Lines = tuple[str, ...]
# The left edge, the top edge, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 61.8
RIGHT = 561.4
USUAL = 7.2
LARGE = 8.4
MEDIUM = 6.6
SMALL = 6.0
PITCH = 8.3
SMALL_PITCH = 7.2
# From the top edge of a line to its baseline, in units of the font size.
ASCENT = 0.718
PAGE_BREAK = "\f"
# Where the next line would be below the last one of a full page.
LAST_TOP = 714

HEADER_ENDS = (355.2, 405.2, 455.1, 505.1, 554.3)
RATE_ENDS = (451.1, 503.4, 555.4)
RATE_CELL_ENDS = (451, 503.1, 554.3)
SUM_ENDS = (503.3, 555.5)
FOOTER = ("Please pay this sample.", "Click here or not.")
NOTES = ("* Nobody pays this tax.",)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """A row: its number, its description, the numbers from left to right, and the small line below it."""

    position: str = "1"
    description: Lines = ("Kite building",)
    numbers: Lines = ("2", "31,07 CHF", "20,00 %", "37,28 CHF", "74,56 CHF")
    details: Lines = ()


DISCOUNT = MadeRow(
    position="",
    description=("Discount (KITE)",),
    numbers=("1", "-2,05 CHF", "20,00 %", "-2,46 CHF", "-2,46 CHF"),
)
ROWS = (MadeRow(details=("Workshop, performance period: 03.02.2031",)), DISCOUNT)

# The wordings that a test may change.
ENGLISH: Mapping[str, str] = MappingProxyType(
    {
        "shop": "Payment provider and licensed reseller of",
        "number": "Invoice No:",
        "date": "Invoice Date:",
        "customer_id": "Customer ID:",
        "customer_email": "Customer email:",
        "position": "Pos",
        "description": "Description",
        "quantity": "Qty",
        "net_price": "Net unit price",
        "rate": "Vat %",
        "gross_price": "Gross unit\nprice",
        "amount": "Total gross",
        "total": "Total",
        "small_rate": "Vat %",
        "net": "Subtotal Net",
        "vat": "VAT",
        "vat_total": "Vat total",
        "payment": "Payment details",
    }
)
DAY = "3. February 2031"
PAYMENT_LEFT = (
    ("Received payment:", ("05.02.2031",)),
    ("Transaction ID:", ("7000000031",)),
    ("Payment method:", ("Credit card (**** 0031)",)),
)
PAYMENT_RIGHT = (
    ("Customer id:", "4000031"),
    ("Customer email:", "kim@kites.example.com"),
    ("Invoice NO:", "KITE-0031"),
    ("Invoice Date:", DAY),
    ("Total:", "72,10 CHF"),
    ("Payment status:", "Paid"),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What an invoice shows."""

    words: Mapping[str, str] = field(default_factory=dict)
    title: str = "Invoice"
    shop: Lines = ("kite-shop",)
    seller: Lines = ("Kites Test Ltd", "3 Invented Way", "Tax number: 31", "VAT ID XX31", "VAT ID YY31")
    buyer: Lines = ("Kim Placeholder", "9 Made-up Road", "VAT ID: ZZ31")
    number: str = "KITE-0031"
    day: str = DAY
    cancelled: str = ""
    # Lines below the number, besides those of the customer.
    customer: Lines | None = None
    rows: tuple[MadeRow | str, ...] = ROWS
    total: str = "72,10 CHF"
    rates: tuple[Lines, ...] = (("20,00 %", "60,09 CHF", "12,01 CHF"),)
    sums: Lines = ("60,09 CHF", "12,01 CHF")
    notes: Lines = NOTES
    footer: Lines = FOOTER
    page_number: str = "Page {page} / {count}"
    payment_left: tuple[tuple[str, Lines], ...] = PAYMENT_LEFT
    payment_right: tuple[tuple[str, str], ...] = PAYMENT_RIGHT
    updated: str = "time updated February 05, 2031 10:31"
    has_payment: bool = True
    # The parts of the totals that start a new page: "rates", "rate rows", "sums" and "notes".
    page_breaks: tuple[str, ...] = ()
    # The space that is left at the end of the first page above the notes, in points.
    room: float = 0
    # Text at any place of the first or the last page.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top edge of the next line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.drawings = [b""]
        self.words = {**ENGLISH, **invoice.words}
        self.top: float = 0

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        baseline = top + ASCENT * size
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), top, text, size)

    def write_columns(self, ends: tuple[float, ...], texts: Lines, size: float) -> None:
        for end, text in zip(ends, texts, strict=True):
            self.write_up_to(end, self.top, text, size)

    def write_headers(self, ends: tuple[float, ...], names: Lines, size: float) -> None:
        """Writes headers, whose lines are centred."""
        for end, name in zip(ends, names, strict=True):
            lines = self.words[name].split("\n")
            height = SMALL_PITCH * (len(lines) - 1)
            top = self.top - height / 2
            for place, line in enumerate(lines):
                self.write_up_to(end, top + SMALL_PITCH * place, line, size)

    def start_page(self) -> None:
        self.drawings.append(b"")
        self.top = 34


def measure(text: str, size: float) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1]
    letters = [widths[letter] for letter in text]
    return sum(letters) * size / 1000


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws an invoice."""
    pages = _Pages(invoice)
    _write_extra(pages, invoice.extra)
    _write_top(pages, invoice)
    _write_table(pages, invoice)
    _write_totals(pages, invoice)
    if invoice.has_payment:
        pages.start_page()
        _write_payment(pages, invoice)
    _write_extra(pages, invoice.late_extra)
    count = len(pages.drawings)
    for index in range(count):
        pages.drawings[index] += _draw_end(invoice, index + 1, count)
    return make_pdf(*pages.drawings)


def _write_extra(pages: _Pages, texts: Iterable[ExtraText]) -> None:
    for text in texts:
        pages.write(*text)


def _draw_end(invoice: MadeInvoice, page: int, count: int) -> bytes:
    """Draws the notice and the number at the end of a page."""
    end = _Pages(invoice)
    end.top = 724.1
    for line in invoice.footer:
        end.write(LEFT + 1.8, end.top, line)
        end.top += PITCH
    number = invoice.page_number.format(page=page, count=count)
    end.write_up_to(RIGHT, end.top + 11.1, number, 12)
    return end.drawings[0]


def _write_top(pages: _Pages, invoice: MadeInvoice) -> None:
    for place, line in enumerate(invoice.seller):
        pages.write_up_to(RIGHT, 29.6 + PITCH * place, line)
    if invoice.shop:
        pages.write(79.2, 55.1, pages.words["shop"], 5.4)
    for place, line in enumerate(invoice.shop):
        pages.write(79.2, 63.3 + SMALL_PITCH * place, line, SMALL)
    pages.top = 104.3
    for line in invoice.buyer:
        pages.write(LEFT, pages.top, line)
        pages.top += PITCH
    pages.top += 15.2
    pages.write(LEFT, pages.top, invoice.title, LARGE)
    pages.top += 28
    words = pages.words
    number = f"{words['number']} {invoice.number}"
    pages.write(LEFT, pages.top, number)
    if invoice.day:
        day = f"{words['date']} {invoice.day}"
        pages.write_up_to(RIGHT, pages.top, day)
    if invoice.cancelled:
        pages.top += PITCH
        pages.write(LEFT, pages.top, invoice.cancelled)
        pages.top += PITCH + 0.7
    customer = (
        f"{words['customer_id']} 4000031",
        f"{words['customer_email']} kim@kites.example.com",
    )
    for line in customer if invoice.customer is None else invoice.customer:
        pages.top += PITCH
        pages.write(LEFT, pages.top, line)


def _write_header(pages: _Pages) -> None:
    words = pages.words
    half = measure(words["position"], MEDIUM) / 2
    pages.write(87 - half, pages.top, words["position"], MEDIUM)
    pages.write(118.3, pages.top, words["description"], MEDIUM)
    pages.write_headers(HEADER_ENDS, ("quantity", "net_price", "rate", "gross_price", "amount"), MEDIUM)


def _write_table(pages: _Pages, invoice: MadeInvoice) -> None:
    pages.top += 33.4
    _write_header(pages)
    pages.top += 20
    for row in invoice.rows:
        if isinstance(row, MadeRow):
            _write_row(pages, row)
            continue
        pages.start_page()
        if row == PAGE_BREAK:
            _write_header(pages)
            pages.top += 20


def _write_row(pages: _Pages, row: MadeRow) -> None:
    first = pages.top
    for place, line in enumerate(row.description):
        pages.write(119, first + SMALL_PITCH * place, line, SMALL)
    height = SMALL_PITCH * (len(row.description) - 1)
    pages.top = first + height / 2
    pages.write_columns(HEADER_ENDS, row.numbers, SMALL)
    pages.write(85.7, pages.top + 4.8, row.position, SMALL)
    pages.top = first + height
    for place, line in enumerate(row.details):
        pages.top += SMALL_PITCH if place else 11.3
        pages.write(125, pages.top, line, SMALL)
    pages.top += 12 if row.details else 15


def _write_totals(pages: _Pages, invoice: MadeInvoice) -> None:
    pages.top += 11.8
    pages.write_up_to(555.25, pages.top, invoice.total)
    start = 555.25 - measure(invoice.total, USUAL)
    pages.write_up_to(start - 8, pages.top, pages.words["total"])
    pages.top += 25.7
    _write_rates(pages, invoice)
    pages.top += 24.2
    _break_before(pages, invoice, "sums")
    pages.write_up_to(398.2, pages.top, pages.words["vat_total"], MEDIUM)
    pages.write_columns(SUM_ENDS, invoice.sums, MEDIUM)
    pages.top += 28.8
    _break_before(pages, invoice, "notes")
    for line in invoice.notes:
        pages.write(LEFT, pages.top, line)
        pages.top += PITCH


def _write_rates(pages: _Pages, invoice: MadeInvoice) -> None:
    _break_before(pages, invoice, "rates")
    pages.write_headers(RATE_ENDS, ("small_rate", "net", "vat"), SMALL)
    _break_before(pages, invoice, "rate rows")
    for rate in invoice.rates:
        pages.top += 15
        pages.write_columns(RATE_CELL_ENDS, rate, SMALL)


def _break_before(pages: _Pages, invoice: MadeInvoice, part: str) -> None:
    if part not in invoice.page_breaks:
        return
    if part == "notes" and len(pages.drawings) == 1:
        # The sums stand at the end of the page.
        distance = LAST_TOP - invoice.room - pages.top
        pages.drawings[0] = move_down(pages.drawings[0], distance)
    pages.start_page()


def _write_payment(pages: _Pages, invoice: MadeInvoice) -> None:
    pages.write(LEFT, 29.4, pages.words["payment"], LARGE)
    pages.write_up_to(RIGHT, 29.4, invoice.updated, LARGE)
    top = 46.1
    for label, texts in invoice.payment_left:
        height = PITCH * (len(texts) - 1)
        name = pages.words.get(label, label)
        pages.write(62.4, top + height / 2, name)
        for place, text in enumerate(texts):
            pages.write(187.3, top + PITCH * place, text)
        top += height + 12
    for place, (label, text) in enumerate(invoice.payment_right, start=1):
        name = pages.words.get(label, label)
        pages.write_up_to(436.3, 46.1 + 12 * place, name)
        pages.write_up_to(RIGHT, 46.1 + 12 * place, text)
