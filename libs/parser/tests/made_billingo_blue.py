"""Makes documents with the blue layout of billingo, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from math import cos, radians, sin
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Mapping

Lines = tuple[str, ...]
# A label with its value. A line break in the value puts its rest on the next line.
Pairs = tuple[tuple[str, str], ...]
# The page, the left edge, the top edge, the text and its size.
ExtraText = tuple[int, float, float, str, float]

# Without a logo and with one.
TITLE_LEFTS = (36, 306.1)
LEFT = 38.4
SECOND = 306.7
STAMP_LEFT = 47.6
LABEL_RIGHT = 427.3
TOTALS_RIGHT = 553.2
SERVICE_RIGHT = 478.2
TITLE = 13.2
PARTY = 12
LARGE = 14.4
STAMP = 10.2
ROW_TEXT = 9
USUAL = 8.4
SMALL = 7.2
TINY = 6
LINE = 12
ROW = 25.8
FOOTER = 780.5
# From the top edge of a line to its baseline, in units of the font size.
ASCENT = 0.793
SLANT = 15
# How much lower the top of a small label is than that of the value on the same baseline.
LABEL_DROP = ASCENT * (USUAL - TINY)
# Between a label and its value.
GAP = 1.5
PAGE_BREAK = "\f"
DETAILS_LEFTS = (44.4, 183, 305.5, 444.1)
COLUMN_ENDS = (232.5, 320.9, 410.7, 453.1, 556.3)

# The wordings that a test may change.
ENGLISH: Mapping[str, str] = MappingProxyType(
    {
        "seller": "SELLER",
        "buyer": "BUYER",
        "tax_number": "VAT ID:",
        "registration": "COMPANY REGISTRATION NUMBER:",
        "eu_tax_number": "EU VAT ID:",
        "account": "BANK ACCOUNT NO.:",
        "iban": "IBAN:",
        "bank": "BANK:",
        "swift": "SWIFT/BIC:",
        "issue": "ISSUE DATE:",
        "supply": "FULFILLMENT DATE:",
        "due": "DUE DATE:",
        "method": "PAYMENT METHOD:",
        "description": "DESCRIPTION",
        "quantity": "QUANTITY",
        "unit_price": "NET UNIT PRICE",
        "net": "NET LINE TOTAL",
        "rate": "VAT",
        "gross": "GROSS LINE TOTAL",
        "net_total": "NET TOTAL:",
        "rate_line": "VAT:",
        "total": "TOTAL DUE:",
        "comment": "COMMENT",
        "page": "PAGE",
    }
)
HEADERS = ("quantity", "unit_price", "net", "rate", "gross")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """A row: its name, the numbers from left to right, and the small print below it."""

    # A line break in a cell puts its rest on the next line.
    name: str = "Tin lantern"
    numbers: Lines = ("4 pcs", "1 819 Ft", "7 276 Ft", "15%", "8 367 Ft")
    note: Lines = ()


CODE_ROW = MadeRow(name="Wrapping", numbers=("1 pcs", "417 Ft", "417 Ft", "XMT", "417 Ft"))


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows."""

    words: Mapping[str, str] = field(default_factory=dict)
    title: str = "ELECTRONIC INVOICE"
    has_logo: bool = False
    number: Lines = ("LAN-2032-17",)
    seller_name: Lines = ("Lanterns Test Ltd",)
    seller_address: Lines = ("Sample Harbour", "17 Invented Quay", "00017")
    seller: Pairs = (
        ("{tax_number}", "70000017-7-17"),
        ("{registration}", "17-70-000017"),
        ("{eu_tax_number}", "EX70000017"),
        ("{account}", "70000017-17000007"),
        ("{iban}", "EX82-70000017-17000007-00000017"),
        ("{bank}", "Invented Bank"),
        ("{swift}", "SAMPLE17"),
    )
    buyer_name: Lines = ("Kim Placeholder",)
    buyer_address: Lines = ("Test Harbour", "5 Made-up Pier", "00025", "20000025-2-25")
    # None leaves a column empty.
    details: tuple[tuple[str, str] | None, ...] = (
        ("{issue}", "2032. 01. 17."),
        ("{supply}", "2032. 01. 15."),
        ("{due}", "2032. 01. 31."),
        ("{method}", "Bank transfer"),
    )
    # A page break continues the table on the next page.
    rows: tuple[MadeRow | str, ...] = (MadeRow(), CODE_ROW)
    net_total: str = "7 693 Ft"
    rates: Pairs = (("15% {rate_line}", "1 091 Ft"), ("XMT {rate_line}", "0 Ft"))
    total: str = "8 784 Ft"
    # An empty line is an empty paragraph, and a page break continues the comment on the next page.
    comment: Lines = ("Keep the glass dry.",)
    # Whether its label has no space below the total.
    is_comment_moved: bool = False
    stamp: str = "PAID"
    # How much lower than usual the stamp is.
    stamp_shift: float = 0
    legal: Lines = ("Keep this with the lantern.",)
    service: Lines = ("Lantern Billing printed this.",)
    page_number: str = "{page}/{count} {word}"
    # Put above the table.
    space: float = 0
    # Whether the texts of a page are in the file from the last one to the first one.
    is_reversed: bool = False
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top edge of the next line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.drawings: list[list[bytes]] = []
        self.words = {**ENGLISH, **invoice.words}
        self.top: float = 0
        self.start_page()

    def start_page(self) -> None:
        """Draws the title and the number, which every page repeats."""
        self.drawings.append([])
        left = TITLE_LEFTS[self.invoice.has_logo]
        self.write(left, 66.9, self.invoice.title, TITLE)
        top = 66.9
        for line in self.invoice.number:
            top += 16.9
            self.write(left, top, line, TITLE)
        # The first line of the body, if it is one of a text.
        self.top = max(124.2, top + 31.5)

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        self.write_on(len(self.drawings), left, top, text, size)

    def write_on(self, page: int, left: float, top: float, text: str, size: float) -> None:
        printed = text.format_map(self.words)
        baseline = top + ASCENT * size
        drawing = self.drawings[page - 1]
        drawing.append(draw_text(left, baseline, printed, size))

    def write_up_to(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        width = measure(text.format_map(self.words), size)
        self.write(right - width, top, text, size)


def measure(text: str, size: float) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1]
    letters = [widths[letter] for letter in text]
    return sum(letters) * size / 1000


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws a document."""
    pages = _Pages(invoice)
    _write_parties(pages)
    _write_details(pages)
    _write_table(pages)
    _write_totals(pages)
    _write_comment(pages)
    _write_ends(pages)
    if invoice.is_reversed:
        for drawing in pages.drawings:
            drawing.reverse()
    drawings = map(b"".join, pages.drawings)
    return make_pdf(*drawings)


def _write_ends(pages: _Pages) -> None:
    """Writes the footers of all pages and the extra texts."""
    invoice = pages.invoice
    count = len(pages.drawings)
    for page in range(1, count + 1):
        word = pages.words["page"]
        printed = invoice.page_number.format(word=word, page=page, count=count)
        pages.write_on(page, LEFT, FOOTER, printed, TINY)
        top = FOOTER + 7.9
        for legal in invoice.legal:
            pages.write_on(page, LEFT, top, legal, TINY)
            top += 8.4
        top = FOOTER + 3.3
        for service in invoice.service:
            left = SERVICE_RIGHT - measure(service, TINY)
            pages.write_on(page, left, top, service, TINY)
            top += 8.4
    for extra in invoice.extra:
        pages.write_on(*extra)


def _write_parties(pages: _Pages) -> None:
    invoice = pages.invoice
    top = pages.top + 2.3
    pages.write(LEFT, top, "{seller}", SMALL)
    pages.write(SECOND, top, "{buyer}", SMALL)
    first = _write_party(pages, LEFT, invoice.seller_name, invoice.seller_address)
    second = _write_party(pages, SECOND, invoice.buyer_name, invoice.buyer_address)
    if invoice.seller:
        first += 5.8
    for pair in invoice.seller:
        first = _write_pair(pages, first, pair)
    pages.top = max(first, second)


def _write_party(pages: _Pages, left: float, name: Lines, address: Lines) -> float:
    """Writes a name and an address, and returns the top edge of the next line."""
    top = pages.top + 14.8
    for line in name:
        pages.write(left, top, line, PARTY)
        top += 14.2
    top += 1.9
    for part in address:
        pages.write(left, top, part)
        top += LINE
    return top


def _write_pair(pages: _Pages, top: float, pair: tuple[str, str]) -> float:
    """Writes a label with its value on the same baseline, and returns the top edge of the next row."""
    label, printed = pair
    first, *others = printed.split("\n")
    if not first:
        # A label alone is higher than one beside its value.
        top += 0.5 - LABEL_DROP
    pages.write(LEFT, top + LABEL_DROP, label, TINY)
    width = measure(label.format_map(pages.words), TINY)
    pages.write(LEFT + width + GAP, top, first)
    for line in others:
        top += 12.6
        pages.write(LEFT, top, line)
    return top + 12.6


def _write_details(pages: _Pages) -> None:
    top = pages.top + 16
    for left, column in zip(DETAILS_LEFTS, pages.invoice.details, strict=True):
        if column:
            label, printed = column
            pages.write(left, top, label, TINY)
            for place, line in enumerate(printed.split("\n")):
                pages.write(left, top + 9.3 + LINE * place, line)
    pages.top = top + 34.3


def _write_table(pages: _Pages) -> None:
    invoice = pages.invoice
    _write_header(pages, pages.top + invoice.space)
    for row in invoice.rows:
        if isinstance(row, MadeRow):
            _write_row(pages, row)
        else:
            pages.start_page()
            _write_header(pages, pages.top + 5.5)


def _write_header(pages: _Pages, top: float) -> None:
    pages.write(LEFT, top, "{description}", TINY)
    for end, name in zip(COLUMN_ENDS, HEADERS, strict=True):
        pages.write_up_to(end, top, pages.words[name], TINY)
    pages.top = top + 22.6


def _write_row(pages: _Pages, row: MadeRow) -> None:
    """Writes a row, whose cells are all centred in it."""
    printed = (row.name, *row.numbers)
    cells = [cell.split("\n") for cell in printed]
    height = LINE * (max(map(len, cells)) - 1)
    middle = pages.top + height / 2
    for place, cell in enumerate(cells):
        top = middle - LINE * (len(cell) - 1) / 2
        for line in cell:
            if place:
                pages.write_up_to(COLUMN_ENDS[place - 1], top, line, ROW_TEXT)
            else:
                pages.write(LEFT, top, line, ROW_TEXT)
            top += LINE
    pages.top += height + ROW
    if row.note:
        pages.top += 12.6 - ROW
        for line in row.note:
            pages.write(LEFT, pages.top, line, SMALL)
            pages.top += 10.6
        pages.top += 25.4 - 10.6


def _write_totals(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.top += 32
    for label, amount in (("{net_total}", invoice.net_total), *invoice.rates):
        pages.write_up_to(LABEL_RIGHT, pages.top, label, TINY)
        pages.write_up_to(TOTALS_RIGHT, pages.top - 2.6, amount)
        pages.top += 27
    pages.write_up_to(LABEL_RIGHT, pages.top, "{total}", TINY)
    pages.write_up_to(TOTALS_RIGHT, pages.top - 3.6, invoice.total, LARGE)


def _write_comment(pages: _Pages) -> None:
    invoice = pages.invoice
    if not (invoice.comment or invoice.stamp):
        return
    pages.top += 43.3
    if invoice.is_comment_moved:
        pages.start_page()
        pages.top += 8.9
    pages.write(LEFT, pages.top, "{comment}", SMALL)
    middle = pages.top + 24.5
    pages.top += 11
    for line in invoice.comment:
        if line == PAGE_BREAK:
            pages.start_page()
            continue
        pages.write(LEFT, pages.top, line, SMALL)
        middle = pages.top + 25.2
        pages.top += 10.7
    if invoice.stamp:
        middle += invoice.stamp_shift
        pages.drawings[-1].append(_draw_stamp(invoice.stamp, middle))


def _draw_stamp(word: str, middle: float) -> bytes:
    """Draws a slanted word around the middle of its height."""
    angle = radians(SLANT)
    across, up = cos(angle), sin(angle)
    height = measure(word, STAMP) * up + STAMP * across
    baseline = middle + height / 2 - 0.207 * STAMP
    left = STAMP_LEFT + ASCENT * STAMP * up
    place = (across, up, -up, across, left, PAGE_HEIGHT - baseline)
    return b"BT /F1 %g Tf %g %g %g %g %g %g Tm (%b) Tj ET " % (STAMP, *place, word.encode("cp1252"))
