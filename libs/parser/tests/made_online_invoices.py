"""Makes invoices with the layout Nav Online, so that a test can change one thing in them."""

from dataclasses import dataclass
from typing import NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# A label and an amount.
Pair = tuple[str, str]
# The page, the left edge, the top and the text.
ExtraText = tuple[int, float, float, str]

LEFT = 24
FIELD = 24.75
CELL = 25.5
BESIDE = 215.97
BESIDE_RIGHT = 345.9
BUYER = 357.4
BUYER_FIELD = 358.13
PERIOD = 111.4
SUMMARY = 133.48
ROW = 134.23
GROUP = 137.51
RIGHT = 571.3
FIELD_RIGHT = 570.5
CELL_RIGHT = 569.77
SIZE = 9
LINE = 12
# From the baseline of a text to its top.
ASCENT = 0.793 * SIZE
# The top of the last line above the thick line at the top, and that of the last line of a page.
TOP_END = 35.95
FOOTER = 815.95
# The lowest top of a line above the footer.
END = 775
TERMS = (FIELD, 145, 268)
COLUMNS = (CELL, 146.7, 207.4, 268, 0, 389.3, 450)
VAT_RATE = 4
# From the first line of a header to its middle.
HALF = 18
# From a header or the details of an item to the next item.
TO_ITEM = 23.25
# The middle of the column with the VAT rate.
VAT_MIDDLE = 358.26


class MadeItem(NamedTuple):
    """The lines of a name, the seven values beside it and the lines below it."""

    names: Lines
    cells: Lines
    details: Lines = ()


JUG = ("3,00", "pcs", "1 250,00", "20%", "750,00", "3 750,00", "4 500,00")
VASE = ("1,00", "pcs", "830,00", "MGN", "0,00", "830,00", "830,00")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What an invoice shows. An empty text is not drawn, but keeps its space."""

    title: str = "INVOICE"
    numbers: Lines = ("Number: ZQ-2031-6",)
    seller: Lines = ("Seller: Maple Test Pottery", "Sampleland 00008 Nowhere, 8 Invented Lane")
    # The numbers of the seller, one below the other.
    seller_rows: Lines = (
        "Local tax number: 00000081-0-00",
        "Registration number: 00008173",
        "Bank account no.: 00000000-00000081-00000000",
    )
    # The number at the right end of the first row, in the earlier design.
    beside: str = ""
    # The label and the number in the second column. Then the bank account stands below its label.
    vat_number: Lines = ()
    status: str = "Workers' cooperative"
    buyer: Lines = ("Buyer: Sam Placeholder", "31 Pretend Road", "Sample City")
    buyer_rows: Lines = ("Local tax number: 00000313-0-00",)
    terms: Lines = (
        "Payment via: card",
        "Delivered: 2031.05.06.",
        "Issued on: 2031.05.08.",
        "Payment due on: 2031.05.21.",
    )
    currency: str = "Currency: HUF"
    period: str = ""
    note: str = ""
    header: tuple[Lines, ...] = (
        ("Item name",),
        ("Quantity",),
        ("Unit of", "quantity"),
        ("Net", "unit price /", "Unit price /", "Tax base"),
        ("VAT rate",),
        ("VAT value",),
        ("Net amount", "of row"),
        ("Amount /", "Amount", "with VAT"),
    )
    items: tuple[MadeItem, ...] = (
        MadeItem(("Clay jug",), JUG, ("Blue glaze",)),
        MadeItem(("Old vase",), VASE, ("Margin scheme, Chipped",)),
    )
    summary: str = "Invoice summary:"
    net: Pair = ("Net invoice value", "4 580,00 HUF")
    heading: str = "VAT rate and VAT value"
    # A rate, an amount and the meaning of a code.
    groups: tuple[Lines, ...] = (("20%", "750,00 HUF"), ("MGN", "0,00 HUF", "Margin scheme"))
    vat: Pair = ("VAT charged in total", "750,00 HUF")
    gross: Pair = ("Gross total of the invoice", "5 330,00 HUF")
    payable: Pair = ("Amount payable:", "5 330,00 HUF")
    program: str = "Made with: Sample Program"
    page_number: str = "Page number: {page}/{count}"
    # Text at any place.
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top of the last line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.drawings: list[bytes] = []
        self.top: float = 0
        self.start()

    def start(self) -> None:
        """Starts a page with the title and the numbers."""
        numbers = self.invoice.numbers
        self.drawings.append(b"")
        self.top = TOP_END - LINE * len(numbers)
        self.write_right(RIGHT, self.invoice.title, *numbers)
        self.top = TOP_END

    def down(self, distance: float) -> None:
        self.top += distance

    def write(self, left: float, *texts: str) -> None:
        """Writes a text, and the others below it, and goes to the last one."""
        for number, text in enumerate(texts):
            self.down(LINE if number else 0)
            self.write_at(len(self.drawings), left, self.top, text)

    def write_right(self, right: float, *texts: str) -> None:
        """Writes texts below each other that end at the same place, and goes to the last one."""
        for number, text in enumerate(texts):
            self.down(LINE if number else 0)
            left = right - measure(text, SIZE)
            self.write_at(len(self.drawings), left, self.top, text)

    def write_at(self, page: int, left: float, top: float, text: str) -> None:
        drawing = draw_text(left, top + ASCENT, text, SIZE) if text else b""
        self.drawings[page - 1] += drawing


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws an invoice, with a page break before each part that does not fit."""
    pages = _Pages(invoice)
    _write_parties(pages, invoice)
    _write_terms(pages, invoice)
    _write_header(pages, 24)
    distance = _write_items(pages, invoice)
    _write_summary(pages, distance)
    _write_last_lines(pages, invoice)
    for extra in invoice.extra:
        pages.write_at(*extra)
    return make_pdf(*pages.drawings)


def _write_parties(pages: _Pages, invoice: MadeInvoice) -> None:
    pages.down(27)
    start = pages.top
    pages.write(BUYER, *invoice.buyer)
    for row in invoice.buyer_rows:
        pages.down(20.25)
        pages.write(BUYER_FIELD, row)
    end = pages.top
    pages.top = start
    pages.write(LEFT, *invoice.seller)
    _write_seller_rows(pages, invoice)
    if invoice.status:
        pages.down(20.25)
        pages.write(LEFT, invoice.status)
    pages.top = max(pages.top, end)


def _write_seller_rows(pages: _Pages, invoice: MadeInvoice) -> None:
    for number, row in enumerate(invoice.seller_rows):
        pages.down(20.25)
        if number == 0:
            pages.write_right(BESIDE_RIGHT, invoice.beside)
        elif number == 1 and invoice.vat_number:
            pages.down(0.75)
            pages.write(BESIDE, *invoice.vat_number)
        pages.write(FIELD, *row.split("\n"))


def _write_terms(pages: _Pages, invoice: MadeInvoice) -> None:
    pages.down(21.75)
    if invoice.terms:
        for left, text in zip(TERMS, invoice.terms, strict=False):
            pages.write(left, text)
        for due_date in invoice.terms[len(TERMS) :]:
            pages.write_right(FIELD_RIGHT, due_date)
        pages.down(22.5)
    pages.write(FIELD, invoice.currency)
    pages.write(PERIOD, invoice.period)
    pages.write_right(FIELD_RIGHT, invoice.note)


def _write_header(pages: _Pages, distance: float) -> None:
    """Writes the labels around one middle, which is that of the longest one."""
    pages.down(distance)
    middle = pages.top + HALF
    for place, lines in enumerate(pages.invoice.header):
        pages.top = middle + LINE / 2
        pages.down(-LINE / 2 * len(lines))
        if place == len(COLUMNS):
            pages.write_right(CELL_RIGHT, *lines)
        else:
            pages.write(_find_left(place, lines[0]), *lines)
    pages.top = middle + HALF


def _write_items(pages: _Pages, invoice: MadeInvoice) -> float:
    """Writes the items, and returns the distance to the summary."""
    if not invoice.items:
        return 23.9
    distance = TO_ITEM
    for item in invoice.items:
        lines = len(item.names) + len(item.details)
        if pages.top + distance + LINE * lines > END:
            pages.start()
            _write_header(pages, 22.5)
            distance = TO_ITEM
        pages.down(distance)
        _write_item(pages, item)
        distance = TO_ITEM if item.details else 29.25
    return distance - 0.75


def _write_item(pages: _Pages, item: MadeItem) -> None:
    *cells, gross = item.cells
    for place, text in enumerate(cells, start=1):
        pages.write(_find_left(place, text), text)
    pages.write_right(CELL_RIGHT, gross)
    pages.write(CELL, *item.names)
    if item.details:
        pages.down(18)
        pages.write(CELL, *item.details)


def _find_left(place: int, text: str) -> float:
    """Returns the left edge of a text in a column. Only the VAT rate is in the middle."""
    if place == VAT_RATE:
        return VAT_MIDDLE - measure(text, SIZE) / 2
    return COLUMNS[place]


def _write_summary(pages: _Pages, distance: float) -> None:
    """Writes the summary, which is never broken over two pages."""
    invoice = pages.invoice
    height = 150 + 40 * len(invoice.groups)
    if pages.top + distance + height > END:
        pages.start()
        distance = 21
    _write_row(pages, distance, SUMMARY, (invoice.summary, ""))
    _write_row(pages, 15.75, ROW, invoice.net)
    _write_groups(pages, invoice)
    _write_row(pages, 21, ROW, invoice.vat)
    _write_row(pages, 21, ROW, invoice.gross)
    pages.down(21)
    pages.write_right(RIGHT, *invoice.payable)


def _write_groups(pages: _Pages, invoice: MadeInvoice) -> None:
    if invoice.groups:
        pages.down(21)
        pages.write(ROW, invoice.heading)
    for number, (rate, amount, *meaning) in enumerate(invoice.groups):
        _write_row(pages, 21 if number else 15.75, GROUP, (rate, amount))
        for line in meaning:
            pages.down(15.75)
            pages.write(GROUP, line)


def _write_row(pages: _Pages, distance: float, left: float, row: Pair) -> None:
    label, amount = row
    pages.down(distance)
    pages.write(left, label)
    pages.write_right(FIELD_RIGHT, amount)


def _write_last_lines(pages: _Pages, invoice: MadeInvoice) -> None:
    count = len(pages.drawings)
    for page in range(1, count + 1):
        printed = invoice.page_number.format(page=page, count=count)
        pages.write_at(page, LEFT, FOOTER, invoice.program)
        pages.write_at(page, RIGHT - measure(printed, SIZE), FOOTER, printed)
