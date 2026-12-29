"""Makes documents with the older layout of billingo, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from math import cos, radians, sin
from operator import add
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from made_billingo import MadeRow, measure
from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_billingo import ExtraText, Lines, MadeParty, Pairs


class Sizes(NamedTuple):
    """The font sizes and the distances of the lines in one state of the design."""

    title: float
    number_line: float
    address: float
    address_line: float
    number: float


SANS = Sizes(15.6, 18, 9, 12, 8.4)
SERIF = Sizes(20.4, 21.8, 10.2, 13.8, 10.2)

TITLE_LEFT = 36
LEFT = 38.4
SECOND = 306.7
DETAIL_LEFTS = (LEFT, 177, SECOND, 445.3)
STAMP = 47.6
LABEL_RIGHT = 441.7
TOTALS_RIGHT = 558
SERVICE_RIGHT = 469.5
PARTY = 14.4
LARGE = 14.4
STAMP_SIZE = 10.2
USUAL = 9
SMALL = 7.2
TINY = 6
LINE = 12
ROW = 13.2
TITLE_TOP = 44
HEADINGS_TOP = 132.5
FOOTER = 780.9
# From the top edge of a line to its baseline, in units of the font size.
ASCENT = 0.793
SLANT = 15
GAP = 1.5
PAGE_BREAK = "\f"
COLUMN_ENDS = (258, 345, 430, 468, 556.1)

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
KITE = MadeRow(numbers=("3 pcs", "2 717,35 Ft", "8 152,05 Ft", "20%", "9 782,46 Ft"))
CODE_ROW = MadeRow(name="Handling", numbers=("1 pcs", "613 Ft", "613 Ft", "TRL", "613 Ft"))


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows."""

    words: Mapping[str, str] = field(default_factory=dict)
    sizes: Sizes = SANS
    title: str = "INVOICE"
    number: Lines = ("KIT-2031-31",)
    seller_name: Lines = ("Kites Test Ltd",)
    seller_address: Lines = ("Sample City", "31 Invented Way", "00031")
    seller: Pairs = (
        ("{tax_number}", "30000031-3-31"),
        ("{registration}", "31-30-000031"),
        ("{eu_tax_number}", "EX30000031"),
        ("{account}", "30000031-31000003"),
        ("{iban}", "EX31300000313100000300000031"),
        ("{bank}", "Made-up Bank"),
        ("{swift}", "BANK3131"),
    )
    buyer_name: Lines = ("Kim Placeholder",)
    buyer_address: Lines = ("Test Springs", "9 Made-up Road", "00039")
    buyer: Pairs = (("{tax_number}", "90000039-3-39"),)
    # The four columns. One without a label is empty, and the others keep their places.
    details: Pairs = (
        ("{issue}", "2031. 02. 04."),
        ("{supply}", "2031. 02. 03."),
        ("{due}", "2031. 02. 18."),
        ("{method}", "Bank transfer"),
    )
    # A page break continues the table on the next page.
    rows: tuple[MadeRow | str, ...] = (KITE, CODE_ROW)
    net_total: str = "8 765 Ft"
    rates: Pairs = (("20% {rate_line}", "1 630 Ft"), ("TRL {rate_line}", "0 Ft"))
    total: str = "10 395 Ft"
    # An empty line is an empty paragraph.
    comment: Lines = ("Fly it on a windy day.",)
    stamp: str = "PAID"
    legal: Lines = ("Keep this with the kite.",)
    service: Lines = ("Kite Billing printed this.",)
    page_number: str = "{page}/{count} {word}"
    # The right edges of the columns, which depend on their texts.
    ends: tuple[float, ...] = COLUMN_ENDS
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
        sizes = self.invoice.sizes
        self.write(TITLE_LEFT, TITLE_TOP, self.invoice.title, sizes.title)
        top = TITLE_TOP + 20.8
        for line in self.invoice.number:
            self.write(TITLE_LEFT, top, line, sizes.title)
            top += sizes.number_line
        self.top = HEADINGS_TOP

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
        size = self.invoice.sizes.number
        first, *others = printed.split("\n")
        drop = ASCENT * (size - TINY)
        self.write(left, top + drop, label, TINY)
        width = measure(label.format_map(self.words), TINY)
        if first:
            self.write(left + width + GAP, top, first, size)
        for line in others:
            top += ROW
            self.write(left, top, line, size)
        return top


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
    pages.write(LEFT, FOOTER, printed, TINY)
    for place, line in enumerate(invoice.legal):
        top = FOOTER + 7.9 + 8.4 * place
        pages.write(LEFT, top, line, TINY)
    for place, line in enumerate(invoice.service):
        top = FOOTER + 3.9 + 8.4 * place
        pages.write_up_to(SERVICE_RIGHT, top, line, TINY)
    for number, left, top, text, size in invoice.extra:
        if number == page:
            pages.write(left, top, text, size)
    return pages.drawings.pop()


def _write_parties(pages: _Pages) -> None:
    invoice = pages.invoice
    top = pages.top
    pages.write(LEFT, top, "{seller}", SMALL)
    pages.write(SECOND, top, "{buyer}", SMALL)
    seller = (invoice.seller_name, invoice.seller_address, invoice.seller)
    buyer = (invoice.buyer_name, invoice.buyer_address, invoice.buyer)
    first = _write_party(pages, LEFT, top, seller)
    pages.top = max(first, _write_party(pages, SECOND, top, buyer))


def _write_party(pages: _Pages, left: float, top: float, party: MadeParty) -> float:
    """Writes a seller or a buyer, and returns the top edge of its last line."""
    name, address, numbers = party
    sizes = pages.invoice.sizes
    top += 14.8
    for line in name:
        pages.write(left, top, line, PARTY)
        top += 16.8
    top += 2
    for line in address:
        pages.write(left, top, line, sizes.address)
        top += sizes.address_line
    top += 19.4 - sizes.address_line
    for pair in numbers:
        top = pages.write_pair(left, top, pair) + ROW
    return top


def _write_details(pages: _Pages) -> None:
    top = pages.top + 15
    lowest = top
    details = pages.invoice.details
    for left, (label, printed) in zip(DETAIL_LEFTS, details, strict=True):
        if not label:
            continue
        pages.write(left, top, label, TINY)
        for place, line in enumerate(printed.split("\n")):
            end = top + LINE * place
            pages.write(left, end + 10.1, line)
            lowest = max(lowest, end)
    pages.top = lowest + 36


def _write_table(pages: _Pages) -> None:
    _write_header(pages, pages.top)
    for row in pages.invoice.rows:
        if isinstance(row, MadeRow):
            _write_row(pages, row)
        else:
            pages.start_page()
            _write_header(pages, 110)


def _write_header(pages: _Pages, top: float) -> None:
    pages.write(LEFT, top, "{description}", TINY)
    for end, name in zip(pages.invoice.ends, HEADERS, strict=True):
        pages.write_up_to(end, top, pages.words[name], TINY)
    pages.top = top + 22.5


def _write_row(pages: _Pages, row: MadeRow) -> None:
    """Writes a row, whose cells are all centred in it."""
    printed = (row.name, *row.numbers)
    cells = [cell.split("\n") for cell in printed]
    height = LINE * (max(map(len, cells)) - 1)
    middle = pages.top + height / 2
    ends = (None, *pages.invoice.ends)
    for end, cell in zip(ends, cells, strict=True):
        top = middle - LINE * (len(cell) - 1) / 2
        for line in cell:
            if end is None:
                pages.write(LEFT, top, line)
            else:
                pages.write_up_to(end, top, line)
            top += LINE
    pages.top += height + 25.8
    if row.note:
        top = pages.top - 25.8 + 12.4
        for line in row.note:
            pages.write(LEFT, top, line, SMALL)
            pages.top = top + 25.2
            top += 10.8


def _write_totals(pages: _Pages) -> None:
    invoice = pages.invoice
    top = pages.top + 31
    for label, amount in (("{net_total}", invoice.net_total), *invoice.rates):
        pages.write_up_to(LABEL_RIGHT, top, label, TINY)
        pages.write_up_to(TOTALS_RIGHT, top - 1.1, amount)
        top += 19.8
    pages.write_up_to(LABEL_RIGHT, top, "{total}", TINY)
    # The currency of a large total has no space beside it.
    first, *others = invoice.total.split("\n")
    pages.write_up_to(TOTALS_RIGHT, top - 3.1, first, LARGE)
    for line in others:
        top += 16.5
        pages.write_up_to(TOTALS_RIGHT, top - 3.1, line, LARGE)
    pages.top = top + 26.5


def _write_comment(pages: _Pages) -> None:
    invoice = pages.invoice
    if not (invoice.comment or invoice.stamp):
        return
    pages.write(LEFT, pages.top, "{comment}", SMALL)
    last = pages.top
    for place, line in enumerate(invoice.comment):
        top = pages.top + 11.2 + 10.8 * place
        pages.write(LEFT, top, line, SMALL)
        last = top
    if invoice.stamp:
        pages.drawings[-1] += _draw_stamp(invoice.stamp, last + 25)


def _draw_stamp(word: str, middle: float) -> bytes:
    """Draws a slanted word around the middle of its height."""
    angle = radians(SLANT)
    across, up = cos(angle), sin(angle)
    height = measure(word, STAMP_SIZE) * up + STAMP_SIZE * across
    baseline = middle + height / 2 - 0.207 * STAMP_SIZE
    left = STAMP + ASCENT * STAMP_SIZE * up
    place = (across, up, -up, across, left, PAGE_HEIGHT - baseline)
    return b"BT /F1 %g Tf %g %g %g %g %g %g Tm (%b) Tj ET " % (STAMP_SIZE, *place, word.encode("cp1252"))
