"""Makes documents with the layout of szamlazz-hu, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_pdfs import draw_text, make_pdf
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

Lines = tuple[str, ...]
# The page, the left edge, the top edge and the text.
ExtraText = tuple[int, float, float, str]

LEFT = 35.2
RIGHT = 562.4
SELLER = 160.5
BANK = 393.2
DETAILS = 345.2
BOX = 349.7
BOX_RIGHT = 557.2
BRAND = 431.1
NAME = 41.1
TITLE = 20.66
HEADING = 14.35
DUE = 11.96
USUAL = 9.96
RATE_SIZE = 8.97
FOOTER = 7.97
TINY = 6.97
LINE = 12
CONTACT_LINE = 9.8
# From the top edge of a line to its baseline, in units of the font size.
ASCENT = 0.718
PAGE_BREAK = "\f"
HEADER_TOP = 324.3
# Of the first row and of a comment on a later page.
LATER_TOP = 212.9

COLUMN_ENDS = (243.1, 311.7, 380.4, 417.8, 483.7, 555.2)
# Where the first column behind the net price starts at least.
RATE_COLUMN = 400
SUM_ENDS = (380.4, 483.7, 555.2)

# The wordings that a test may change.
ENGLISH: Mapping[str, str] = MappingProxyType(
    {
        "bank": "Bank name:",
        "account": "Account number:",
        "tax_number": "Tax number:",
        "phone": "Phone:",
        "number": "Number:",
        "buyer": "BUYER:",
        "method": "Payment method:",
        "order": "Order number:",
        "supply": "Date of supply:",
        "issue": "Date of issue:",
        "due": "Payment due:",
        "description": "Description",
        "quantity": "Qty.",
        "unit_price": "Unit price",
        "net": "Net price",
        "rate": "VAT",
        "vat": "VAT value",
        "gross": "Gross price",
        "continued": "(continued on the next page)",
        "sums": "Total:",
        "rate_line": "VAT",
        "total": "Total:",
        "signature": "The invoice is valid without signature and stamp!",
        "mail": "Mail to:",
        "page": "Page",
    }
)
HEADERS = ("quantity", "unit_price", "net", "rate", "vat", "gross")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """A row: the lines of its name, the numbers from left to right, and the small print below it."""

    name: Lines = ("Paper lantern",)
    # A line break inside a number puts its rest on the next line.
    numbers: Lines = ("2 pcs", "1 370", "2 740", "20%", "548", "3 288")
    note: Lines = ()


CODE_ROW = MadeRow(
    name=("Handling",),
    numbers=("1 pcs", "430", "430", "TRL", "0", "430"),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows."""

    words: Mapping[str, str] = field(default_factory=dict)
    logo: str = "L"
    seller: Lines = ("Lanterns Test Ltd", "31 Invented Way", "{tax_number} 30000031-3-31")
    bank: Lines = ("{bank} Made-up Bank", "{account}", "30000031-31000003-00000031")
    title: Lines = ("INVOICE",)
    sentence: str = ""
    number: Lines = ("{number} LAN-2031-31",)
    buyer: Lines = ("Kim Placeholder", "9 Made-up Road", "{tax_number} 90000039-3-39")
    # The rows above the coloured box, and the one in it.
    details: tuple[tuple[str, Lines], ...] = (
        ("{method}", ("bank transfer",)),
        ("{order}", ("LA-7031",)),
        ("{supply}", ("2031.02.03.",)),
        ("{issue}", ("2031.02.04.",)),
    )
    due: tuple[str, str] | None = ("{due}", "2031.02.18.")
    # A page break continues the table on the next page, or puts the totals there.
    rows: tuple[MadeRow | str, ...] = (MadeRow(), CODE_ROW)
    sums: Lines = ("3 170", "548", "3 718")
    rates: tuple[tuple[str, str], ...] = (("{rate_line} 20 %:", "548"), ("Trellis relief:", "0"))
    total: str = "3 718 Ft"
    # An empty line is an empty paragraph.
    comment: Lines = ()
    contacts: Lines = ("{mail} 31 Sample City", "{phone} +31000000031")
    note: str = "Lantern Billing lives in Sample City."
    has_brand: bool = False
    page_number: str = "{word} {page}/{count}"
    # The space between two words, as a part of the font size, if there are no space characters. The originals have none.
    gap: float | None = None
    # How much further right than usual the first columns of numbers end.
    shift: float = 0
    # How much further down than usual the comment starts.
    comment_shift: float = 0
    # The space left below a comment that goes on on the next page.
    room: float = 0
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top edge of the next line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.drawings = [b""]
        self.words = {**ENGLISH, **invoice.words}
        self.top: float = 0
        self.start_page()

    def start_page(self) -> None:
        """Draws what every page repeats."""
        if self.top:
            self.drawings.append(b"")
        self.top = LATER_TOP
        _write_top(self)

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        printed = text.format_map(self.words)
        baseline = top + ASCENT * size
        gap = self.invoice.gap
        if gap is None:
            self.drawings[-1] += draw_text(left, baseline, printed, size)
            return
        for word in printed.split():
            self.drawings[-1] += draw_text(left, baseline, word, size)
            left += measure(word, size) + gap * size

    def write_up_to(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        printed = text.format_map(self.words)
        left = right - self.measure(printed, size)
        self.write(left, top, printed, size)

    def measure(self, printed: str, size: float) -> float:
        """Measures a text with its gaps."""
        gap = self.invoice.gap
        if gap is None:
            return measure(printed, size)
        words = printed.split()
        letters = "".join(words)
        gaps = len(words) - 1
        return measure(letters, size) + gaps * gap * size

    def write_block(self, left: float, top: float, lines: Iterable[str], step: float = LINE) -> None:
        for line in lines:
            self.write(left, top, line)
            top += step

    def write_block_up_to(self, right: float, top: float, lines: Iterable[str]) -> None:
        for line in lines:
            self.write_up_to(right, top, line)
            top += LINE


def measure(text: str, size: float) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1]
    letters = [widths[letter] for letter in text]
    return sum(letters) * size / 1000


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws a document."""
    pages = _Pages(invoice)
    _write_people(pages)
    _write_table(pages)
    _write_totals(pages)
    _write_comment(pages)
    count = len(pages.drawings)
    for index in range(count):
        end = _draw_end(pages, index + 1, count)
        pages.drawings[index] += end
    return make_pdf(*pages.drawings)


def _draw_end(pages: _Pages, page: int, count: int) -> bytes:
    """Draws the end of a page and the extra texts."""
    invoice = pages.invoice
    pages.drawings.append(b"")
    word = pages.words["page"]
    number = invoice.page_number.format(word=word, page=page, count=count)
    half = pages.measure(number, FOOTER) / 2
    pages.write(302.6 - half, 786.4, number, FOOTER)
    top = 786.4 if invoice.has_brand else 763.7
    for line in reversed(invoice.contacts):
        pages.write(LEFT, top, line, FOOTER)
        top -= CONTACT_LINE
    if invoice.has_brand:
        pages.write(BRAND, 757.5, "LANTERN BILL", TITLE)
        pages.write(BRAND, 777.4, "LIGHT AND EASY", TINY)
        pages.write(BRAND, 787.2, invoice.note, TINY)
    elif invoice.note:
        pages.write(LEFT, 786.4, invoice.note, FOOTER)
    for number_of_page, left, top, text in invoice.extra:
        if number_of_page == page:
            pages.write(left, top, text)
    return pages.drawings.pop()


def _write_top(pages: _Pages) -> None:
    invoice = pages.invoice
    if invoice.logo:
        pages.write(43.7, 53.4, invoice.logo, 56.7)
    top = 76 - LINE * len(invoice.seller) / 2
    pages.write_block(SELLER, top, invoice.seller)
    pages.write_block(BANK, top, invoice.bank)
    top = 124.5
    for line in reversed(invoice.title):
        pages.write_up_to(RIGHT, top, line, TITLE)
        top -= 24.7
    if invoice.sentence:
        pages.write(LEFT, 157, invoice.sentence)
    pages.write_block_up_to(RIGHT, 157, invoice.number)


def _write_people(pages: _Pages) -> None:
    invoice = pages.invoice
    if invoice.buyer:
        pages.write(LEFT, 213.5, "{buyer}", HEADING)
        pages.write_block(LEFT, 231.3, invoice.buyer, 14)
    top = 211.8
    for label, texts in invoice.details:
        pages.write(DETAILS, top, label)
        pages.write_block_up_to(RIGHT, top, texts)
        others = len(texts) - 1
        top += LINE * others
        top += 12.6 if others else 14
    if invoice.due:
        name, day = invoice.due
        pages.write(BOX, top + 4.5, name)
        pages.write_up_to(BOX_RIGHT, top + 3.7, day, DUE)


def _shift_ends(pages: _Pages, ends: tuple[float, ...]) -> tuple[float, ...]:
    """Moves the columns before the one of the rates."""
    shift = pages.invoice.shift
    moved = [end + shift for end in ends if end < RATE_COLUMN]
    return (*moved, *ends[len(moved) :])


def _write_header(pages: _Pages, top: float) -> None:
    pages.write(LEFT, top, "{description}")
    for end, name in zip(_shift_ends(pages, COLUMN_ENDS), HEADERS, strict=True):
        pages.write_up_to(end, top, pages.words[name])
    pages.top = top + 20


def _write_table(pages: _Pages) -> None:
    _write_header(pages, HEADER_TOP)
    for place, row in enumerate(pages.invoice.rows, start=1):
        if isinstance(row, MadeRow):
            _write_row(pages, row)
            continue
        if place < len(pages.invoice.rows):
            pages.write_up_to(555.1, pages.top - 0.5, "{continued}", TINY)
        pages.start_page()
        _write_header(pages, LATER_TOP)


def _write_row(pages: _Pages, row: MadeRow) -> None:
    pages.write_block(NAME, pages.top, row.name)
    height = len(row.name)
    ends = _shift_ends(pages, COLUMN_ENDS)
    for end, number in zip(ends, row.numbers, strict=True):
        parts = number.split("\n")
        pages.write_block_up_to(end, pages.top, parts)
        height = max(height, len(parts))
    pages.top += LINE * (height - 1) + 16.9
    if not row.note:
        return
    pages.top -= 0.5
    for line in row.note:
        pages.write(NAME, pages.top, line, TINY)
        pages.top += 8
    pages.top += 12.6


def _write_totals(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.top += 6.8
    pages.write(LEFT, pages.top, "{sums}")
    ends = _shift_ends(pages, SUM_ENDS)
    for end, amount in zip(ends, invoice.sums, strict=True):
        pages.write_block_up_to(end, pages.top, amount.split("\n"))
    height = max(map(_count_lines, invoice.sums))
    pages.top += 1.5 + LINE * height
    for label, amount in invoice.rates:
        pages.write_up_to(483.4, pages.top, f"{label} {amount}", RATE_SIZE)
        pages.top += 11
    pages.top += 26.2 if invoice.rates else 24.6
    pages.write_up_to(559.2, pages.top, "{total}", HEADING)
    pages.write_up_to(559.2, pages.top + 20.5, invoice.total, HEADING)
    pages.top += 40
    if pages.words["signature"]:
        pages.write_up_to(560.8, pages.top, "{signature}", TINY)
        pages.top += 18.8
    else:
        pages.top += 6.3


def _count_lines(amount: str) -> int:
    return len(amount.split("\n"))


def _write_comment(pages: _Pages) -> None:
    """Writes the comment, which goes on on the next page if this one is full."""
    invoice = pages.invoice
    end = 744 - CONTACT_LINE * len(invoice.contacts) - invoice.room
    pages.top += invoice.comment_shift
    for line in invoice.comment:
        if pages.top + LINE > end:
            pages.start_page()
        if line:
            pages.write(LEFT, pages.top, line)
            pages.top += LINE
        else:
            pages.top += 17.6
