"""Makes documents with the layout of billingo, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from math import cos, radians, sin
from operator import add
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Mapping

Lines = tuple[str, ...]
# A label with its value. A line break in the value puts its rest on the next line.
Pairs = tuple[tuple[str, str], ...]
# The name, the address and the numbers of a seller or a buyer.
MadeParty = tuple[Lines, Lines, Pairs]
# The page, the left edge, the top edge, the text and its size.
ExtraText = tuple[int, float, float, str, float]

TITLE_LEFT = 36
LEFT = 38.4
SECOND = 305.5
INDEX = 41.4
NAME = 61.8
NOTE = 63
STAMP = 47.6
STAMP_SIZE = 10.2
LARGE_RIGHT = 558.6
LABEL_RIGHT = 413
TOTALS_RIGHT = 558
SERVICE_RIGHT = 469.5
TITLE = 18.6
NUMBER = 25.2
PARTY = 14.4
LARGE = 28.8
TOTALS = 11.4
USUAL = 10.2
ITALIC = 9
SMALL = 7.2
LINE = 12
ROW = 13.2
FOOTER = 772.2
# From the top edge of a line to its baseline, in units of the font size.
ASCENT = 0.793
SLANT = 15
# How much lower the top of a small label is than that of the value on the same baseline.
LABEL_DROP = ASCENT * (USUAL - SMALL)
LARGE_LABEL_DROP = ASCENT * (LARGE - SMALL)
# Between a label and its value, and between the label and the amount of the total.
GAP = 1.5
LARGE_GAP = 5.4
PAGE_BREAK = "\f"
COLUMN_ENDS = (258.8, 339.4, 421, 459.6, 553.3)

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
        "large": "TOTAL DUE:",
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
        "page": "Page",
    }
)
HEADERS = ("quantity", "unit_price", "net", "rate", "gross")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """A row: its name, the numbers from left to right, and the small print below it."""

    # A line break in a cell puts its rest on the next line.
    name: str = "Paper kite"
    numbers: Lines = ("3 pcs", "2 717,35 Ft", "8 152,05 Ft", "20%", "9 782,46 Ft")
    note: Lines = ()


CODE_ROW = MadeRow(name="Handling", numbers=("1 pcs", "613 Ft", "613 Ft", "TRL", "613 Ft"))


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows."""

    words: Mapping[str, str] = field(default_factory=dict)
    title: str = "Invoice"
    title_size: float = TITLE
    number: Lines = ("KIT-2031-31",)
    seller_name: Lines = ("Kites Test Ltd",)
    seller_address: Lines = ("Sample City", "31 Invented Way", "00031")
    seller: Pairs = (
        ("{tax_number}", "30000031-3-31"),
        ("{registration}", "31-30-000031"),
        ("{eu_tax_number}", "EX30000031"),
        ("{account}", "30000031-31000003"),
        ("{iban}", "EX33300000313100000300000031"),
        ("{bank}", "Made-up Bank"),
        ("{swift}", "SAMPLE31"),
    )
    buyer_name: Lines = ("Kim Placeholder",)
    buyer_address: Lines = ("Test Springs", "9 Made-up Road", "00039")
    buyer: Pairs = (("{tax_number}", "90000039-3-39"),)
    left: Pairs = (("{issue}", "2031. 02. 04."), ("{supply}", "2031. 02. 03."))
    right: Pairs = (("{due}", "2031. 02. 18."), ("{method}", "Bank transfer"))
    large: str = "10 395 Ft"
    # A page break continues the table on the next page.
    rows: tuple[MadeRow | str, ...] = (MadeRow(), CODE_ROW)
    net_total: str = "8 765 Ft"
    rates: Pairs = (("20% {rate_line}", "1 630 Ft"), ("TRL {rate_line}", "0 Ft"))
    total: str = "10 395 Ft"
    # An empty line is an empty paragraph, and a page break continues the comment on the next page.
    comment: Lines = ("Fly it on a windy day.",)
    stamp: str = "PAID"
    stamp_shift: float = 0
    legal: Lines = ("Keep this with the kite.",)
    service: Lines = ("Kite Billing printed this.",)
    page_number: str = "{page}/{count} {word}"
    # The number of the first row.
    start: int = 1
    # Put above the total.
    space: float = 0
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top edge of the next line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.drawings: list[bytes] = []
        self.words = {**ENGLISH, **invoice.words}
        self.top: float = 0
        self.start_page()

    def start_page(self) -> None:
        """Draws the title and the number, which every page repeats."""
        self.drawings.append(b"")
        self.write(TITLE_LEFT, 52.7, self.invoice.title, self.invoice.title_size)
        self.top = 73.2
        for line in self.invoice.number:
            self.write(TITLE_LEFT, self.top, line, NUMBER)
            self.top += 30
        self.top = max(self.top, 103.2) - 30

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        printed = text.format_map(self.words)
        baseline = top + ASCENT * size
        self.drawings[-1] += draw_text(left, baseline, printed, size)

    def write_up_to(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        width = measure(text.format_map(self.words), size)
        self.write(right - width, top, text, size)

    def write_pair(self, left: float, top: float, pair: tuple[str, str]) -> float:
        """Writes a label with its value on the same baseline, and returns the top edge of the last line."""
        label, printed = pair
        first, *others = printed.split("\n")
        self.write(left, top + LABEL_DROP, label, SMALL)
        width = measure(label.format_map(self.words), SMALL)
        if first:
            self.write(left + width + GAP, top, first)
        for line in others:
            top += ROW
            self.write(left, top, line)
        return top

    def write_pairs(self, left: float, top: float, pairs: Pairs) -> float:
        """Writes some rows, and returns the top edge of the next one."""
        for pair in pairs:
            top = self.write_pair(left, top, pair) + ROW
        return top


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
    drawings = list(pages.drawings)
    numbers = range(1, len(drawings) + 1)
    ends = [_draw_end(pages, page, len(drawings)) for page in numbers]
    return make_pdf(*map(add, drawings, ends, strict=True))


def _draw_end(pages: _Pages, page: int, count: int) -> bytes:
    """Draws the footer of a page and the extra texts."""
    invoice = pages.invoice
    pages.drawings.append(b"")
    word = pages.words["page"]
    printed = invoice.page_number.format(word=word, page=page, count=count)
    pages.write(LEFT, FOOTER, printed, SMALL)
    for place, line in enumerate(invoice.legal, start=1):
        pages.write(LEFT, FOOTER + 8.4 * place, line, SMALL)
    for place, line in enumerate(invoice.service):
        top = FOOTER + 2 + 8.4 * place
        pages.write_up_to(SERVICE_RIGHT, top, line, SMALL)
    for number, left, top, text, size in invoice.extra:
        if number == page:
            pages.write(left, top, text, size)
    return pages.drawings.pop()


def _write_parties(pages: _Pages) -> None:
    invoice = pages.invoice
    top = pages.top + 50.7
    pages.write(LEFT, top, "{seller}", SMALL)
    pages.write(SECOND, top, "{buyer}", SMALL)
    seller = (invoice.seller_name, invoice.seller_address, invoice.seller)
    buyer = (invoice.buyer_name, invoice.buyer_address, invoice.buyer)
    first = _write_party(pages, LEFT, top, seller)
    pages.top = max(first, _write_party(pages, SECOND, top, buyer))


def _write_party(pages: _Pages, left: float, top: float, party: MadeParty) -> float:
    """Writes a seller or a buyer, and returns the top edge of its last line."""
    name, address, numbers = party
    top += 27
    for line in name:
        pages.write(left, top, line, PARTY)
        top += 16.8
    top += 4.4
    for line in address:
        pages.write(left, top, line)
        top += LINE
    if not numbers:
        return top - LINE
    return pages.write_pairs(left, top + 8.6, numbers) - ROW


def _write_details(pages: _Pages) -> None:
    invoice = pages.invoice
    top = pages.top + 31.9
    first = pages.write_pairs(LEFT, top, invoice.left)
    second = pages.write_pairs(SECOND, top, invoice.right)
    lowest = max(first, second, top + 2 * ROW)
    pages.top = lowest + 18


def _write_table(pages: _Pages) -> None:
    invoice = pages.invoice
    top = pages.top + invoice.space
    pages.write_up_to(LARGE_RIGHT, top, invoice.large, LARGE)
    end = LARGE_RIGHT - measure(invoice.large, LARGE) - LARGE_GAP
    pages.write_up_to(end, top + LARGE_LABEL_DROP, "{large}", SMALL)
    _write_header(pages, top + 41.3)
    number = invoice.start
    for row in invoice.rows:
        if isinstance(row, MadeRow):
            _write_row(pages, number, row)
            number += 1
        else:
            pages.start_page()
            _write_header(pages, pages.top + 58.1)


def _write_header(pages: _Pages, top: float) -> None:
    pages.write(NAME, top, "{description}", SMALL)
    for end, name in zip(COLUMN_ENDS, HEADERS, strict=True):
        pages.write_up_to(end, top, pages.words[name], SMALL)
    pages.top = top + 24.8


def _write_row(pages: _Pages, number: int, row: MadeRow) -> None:
    """Writes a row, whose cells are all centred in it."""
    printed = (row.name, *row.numbers)
    cells = [cell.split("\n") for cell in printed]
    height = LINE * (max(map(len, cells)) - 1)
    middle = pages.top + height / 2
    pages.write(INDEX, middle, str(number))
    for place, cell in enumerate(cells):
        top = middle - LINE * (len(cell) - 1) / 2
        for line in cell:
            if place:
                pages.write_up_to(COLUMN_ENDS[place - 1], top, line)
            else:
                pages.write(NAME, top, line)
            top += LINE
    pages.top += height + 26.4
    if row.note:
        pages.top -= 13.9
        for line in row.note:
            pages.write(NOTE, pages.top, line, ITALIC)
            pages.top += 10.8
        pages.top += 14


def _write_totals(pages: _Pages) -> None:
    invoice = pages.invoice
    first, last = ("{net_total}", invoice.net_total), ("{total}", invoice.total)
    totals = (first, *invoice.rates, last)
    pages.top += 18.8
    for label, amount in totals:
        pages.write_up_to(LABEL_RIGHT, pages.top + 1.2, label, SMALL)
        pages.write_up_to(TOTALS_RIGHT, pages.top, amount, TOTALS)
        pages.top += 18.7
    pages.top += 26 - 18.7


def _write_comment(pages: _Pages) -> None:
    invoice = pages.invoice
    if not (invoice.comment or invoice.stamp):
        return
    pages.write(LEFT, pages.top, "{comment}", SMALL)
    middle = pages.top + 24
    pages.top += 15.4
    for line in invoice.comment:
        if line == PAGE_BREAK:
            pages.start_page()
            pages.top += 52.3
            continue
        pages.write(LEFT, pages.top, line, ITALIC)
        middle = pages.top + 26.4
        pages.top += LINE
    if invoice.stamp:
        middle += invoice.stamp_shift
        pages.drawings[-1] += draw_stamp(invoice.stamp, middle)


def draw_stamp(word: str, middle: float) -> bytes:
    """Draws a slanted word around the middle of its height."""
    angle = radians(SLANT)
    across, up = cos(angle), sin(angle)
    height = measure(word, STAMP_SIZE) * up + STAMP_SIZE * across
    baseline = middle + height / 2 - 0.207 * STAMP_SIZE
    left = STAMP + ASCENT * STAMP_SIZE * up
    place = (across, up, -up, across, left, PAGE_HEIGHT - baseline)
    return b"BT /F1 %g Tf %g %g %g %g %g %g Tm (%b) Tj ET " % (STAMP_SIZE, *place, word.encode("cp1252"))
