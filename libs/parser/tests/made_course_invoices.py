"""Makes invoices with the layout Hotmart, so that a test can change one thing in them."""

from dataclasses import dataclass
from itertools import zip_longest

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# A number, the lines of a description, a quantity, a unit price and a total. A line break continues one of the last three.
MadeItem = tuple[str, Lines, str, str, str]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 20
BUYER = 68.3
LABEL = 262.2
PRINTED = 464.2
SMALL_PRINT = 35
TOTAL_LABEL_END = 449.6
AMOUNT_END = 549.6
USUAL = 12
TABLE = 11
PAGE_BREAK = "\f"
EURO = "€"
# From a line of the table to the next one of the same row.
LINE = 15.75
# The standard font of the tests has no sign of the euro without this encoding, and the PDF does not state its width.
FONT = b"/Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding"
RESOURCES = b"<< /Font << /F1 << %b >> >> >>" % FONT


@dataclass(frozen=True, slots=True, kw_only=True)
class CourseInvoice:
    """What an invoice shows.

    A page break is the start of the number of an item, of a line of a description, of a label or of a small text.
    """

    title: str = "Invoice"
    seller: Lines = ("Maple Test Lessons", "8 Invented Lane", "Placeholder Town", "VAT# QQ0011")
    # A label and the lines beside it.
    numbers: tuple[Lines, ...] = (
        ("Invoice #", "T-501"),
        ("Transaction #", "TR-9"),
        ("Statement Descriptor", "MAPLE LESSONS"),
        ("Purchase date", "23/05/2031"),
        ("Issue Date", "24/05/2031"),
    )
    buyer_label: str = "Bill To"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere", "E-Mail: sam@example.com", "VAT QQ 123456")
    header: Lines = ("#", "Item", "Quantity", "Unit Price", "Total")
    items: tuple[MadeItem, ...] = (
        ("1", ("Pottery lesson", "Online"), "2", "EUR 40.00", "EUR 80.00"),
        ("2", ("Clay",), "3", "EUR 6.50", "EUR 19.50"),
    )
    totals: tuple[tuple[str, str], ...] = (
        ("Subtotal", "EUR 99.50"),
        ("VAT Total  (10.00%) *", "EUR 9.95"),
        ("Installment fee", "EUR 1.25"),
        ("Amount is paid in full", "EUR 110.70"),
    )
    # The distance from the line above, and the text.
    small: tuple[tuple[float, str], ...] = (
        (41.25, "* Pretend tax"),
        (21.75, "If you have any questions, access our Help Center help.maple.example.com"),
    )
    # The highest place of the table; one near the end of the page makes it full.
    table_top: float = 336.75
    # Whether the table header is repeated on the next pages.
    repeats_header: bool = True
    # Text at any place of the first page and of the last one, which is not scaled.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()
    # Text on every page, with its number and their count.
    added: tuple[ExtraText, ...] = ()
    scale: float = 1


class _Pages:
    """The drawings of the pages so far, and the place of the last line."""

    def __init__(self, invoice: CourseInvoice) -> None:
        self.drawings = [b""]
        self.baseline: float = 0
        self.invoice = invoice

    def write(self, left: float, text: str, size: float) -> None:
        scale = self.invoice.scale
        baseline = self.baseline * scale
        drawing = _draw(left * scale, baseline, text, size * scale)
        self.drawings[-1] += drawing

    def write_up_to(self, right: float, text: str, size: float = TABLE) -> None:
        self.write(right - _measure(text, size), text, size)

    def write_centred(self, middle: float, text: str) -> None:
        width = _measure(text, TABLE)
        self.write(middle - width / 2, text, TABLE)

    def write_header(self) -> None:
        middles = (29.25, 158.6, 318.6, 403.6, 503.6)
        for middle, text in zip(middles, self.invoice.header, strict=True):
            self.write_centred(middle, text)

    def go_on(self, text: str, distance: float, *, at_top: float) -> str:
        """Goes down, or to the next page if the text starts with a page break; returns the text without it."""
        if not text.startswith(PAGE_BREAK):
            self.baseline += distance
            return text
        self.drawings.append(b"")
        self.baseline = 48.75
        if self.invoice.repeats_header:
            self.write_header()
            self.baseline += at_top
        return text.removeprefix(PAGE_BREAK)


def make_invoice(invoice: CourseInvoice) -> bytes:
    pages = _Pages(invoice)
    _write_top(pages, invoice)
    _write_table(pages, invoice)
    for distance, text in invoice.small:
        printed = pages.go_on(text, distance, at_top=distance)
        pages.write(SMALL_PRINT, printed, 8.5)
    for extra in invoice.extra:
        pages.drawings[0] += _draw(*extra)
    for late in invoice.late_extra:
        pages.drawings[-1] += _draw(*late)
    _write_added(pages, invoice.added)
    return make_pdf(*pages.drawings, extra={3: RESOURCES})


def _write_added(pages: _Pages, added: tuple[ExtraText, ...]) -> None:
    """Writes the texts that are on every page."""
    count = len(pages.drawings)
    for index in range(count):
        for left, baseline, text, size in added:
            printed = text.format(number=index + 1, count=count)
            pages.drawings[index] += _draw(left, baseline, printed, size)


def _write_top(pages: _Pages, invoice: CourseInvoice) -> None:
    pages.baseline = 66
    pages.write(LABEL, invoice.title, 24)
    pages.baseline = 111.75
    for line in invoice.seller:
        pages.write(LEFT, line, USUAL)
        pages.baseline += 17.25
    pages.baseline = 89.25
    for label, *lines in invoice.numbers:
        if not lines:
            pages.baseline -= 3
        pages.write(LABEL, label, 10)
        for line in lines:
            pages.write(PRINTED, line, USUAL)
            pages.baseline += 17.25
        pages.baseline += 4.5 if lines else 22
    pages.baseline = max(pages.baseline + 23.25, 227.25)
    pages.write(LEFT, invoice.buyer_label, USUAL)
    for line in invoice.buyer:
        pages.write(BUYER, line, USUAL)
        pages.baseline += 17.25


def _write_table(pages: _Pages, invoice: CourseInvoice) -> None:
    pages.baseline = max(pages.baseline + 24, invoice.table_top)
    pages.write_header()
    distance: float = 18
    for number, description, *amounts in invoice.items:
        printed = pages.go_on(number, distance, at_top=18)
        pages.write_centred(29.25, printed)
        first_line = pages.baseline
        line_count = _write_numbers(pages, *amounts)
        pages.baseline = first_line
        _write_description(pages, description)
        # The numbers can take more lines than the description.
        more_lines = max(0, line_count - len(description))
        distance = 19.5 + more_lines * LINE
    _write_totals(pages, invoice, distance + 17.25)


def _write_numbers(pages: _Pages, *amounts: str) -> int:
    """Writes the numbers of an item, and returns how many lines they take."""
    columns = [amount.split("\n") for amount in amounts]
    for quantity, unit_price, total in zip_longest(*columns, fillvalue=""):
        pages.write_centred(318.6, quantity)
        pages.write_centred(403.6, unit_price)
        pages.write_up_to(AMOUNT_END, total)
        pages.baseline += LINE
    return max(map(len, columns))


def _write_totals(pages: _Pages, invoice: CourseInvoice, distance: float) -> None:
    for label, amount in invoice.totals:
        printed = pages.go_on(label, distance, at_top=36.75)
        pages.write_up_to(TOTAL_LABEL_END, printed)
        first, *others = amount.split("\n")
        pages.write_up_to(AMOUNT_END, first)
        for line in others:
            pages.baseline += LINE
            pages.write_up_to(AMOUNT_END, line)
        distance = 19.5


def _write_description(pages: _Pages, description: Lines) -> None:
    for place, line in enumerate(description):
        printed = pages.go_on(line, LINE if place else 0, at_top=LINE)
        pages.write_centred(158.6, printed)


def _measure(text: str, size: float) -> float:
    # The width of the sign of the euro is that of a digit.
    return measure(text.replace(EURO, "0"), size)


def _draw(left: float, baseline: float, text: str, size: float) -> bytes:
    # The tests write no "~", so it can stand for the sign of the euro.
    drawing = draw_text(left, baseline, text.replace(EURO, "~"), size)
    return drawing.replace(b"~", rb"\200")
