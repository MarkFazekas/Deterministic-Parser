"""Makes documents with the layout of alza, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_pdfs import draw_text, make_pdf
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

Lines = tuple[str, ...]
# Words with the texts beside them.
Pairs = tuple[tuple[str, str], ...]
# The page, the left edge, the top edge and the text.
ExtraText = tuple[int, float, float, str]

LEFT = 15.9
VALUE_LEFT = 135
BUYER = 305.1
USUAL = 8.9
WIDE = 9.9
SMALL = 9
TITLE = 13.9
LINE = 10.5
MIDDLE = 297.3
# From the top edge of a line to its baseline, in units of the font size.
ASCENT = 0.793
PAGE_BREAK = "\f"

# The left edges of the headers, whose last one ends at the right edge of the table.
HEADERS: Mapping[str, float] = MappingProxyType(
    {
        "code": 15.9,
        "name": 57,
        "quantity": 242.2,
        "unit_price": 277.6,
        "net": 337.2,
        "vat": 420,
        "vat_rate": 445,
        "gross": 506.7,
    }
)
TABLE_RIGHT = 579.3
COLUMN_ENDS = (259.5, 318.7, 378.3, 437.7, 469.1, 528.4, 577.3)

# The wordings that a test may change.
ENGLISH: Mapping[str, str] = MappingProxyType(
    {
        "title": "Invoice",
        "subtitle": "Warranty card and receipt",
        "seller": "Seller:",
        "seller_registration": "Reg. no.:",
        "seller_tax": "Tax no.:",
        "seller_vat": "Community VAT no.:",
        "website": "Web:",
        "contact": "Contact:",
        "seller_phone": "Phone:",
        "kind": "VAT invoice:",
        "issue": "Date of issue:",
        "supply": "Transaction:",
        "due": "Payment due:",
        "received": "Goods received on",
        "method": "Payment method:",
        "bank": "Bank account:",
        "bank_name": "Bank:",
        "iban": "IBAN:",
        "currency": "Currency:",
        "bic": "BIC/SWIFT code:",
        "account": "Account number:",
        "original_number": "Invoice:",
        "original_date": "Original invoice date:",
        "reference": "Reference no.:",
        "buyer": "Customer:",
        "buyer_registration": "Reg. no.:",
        "buyer_tax": "Tax no.:",
        "buyer_vat": "VAT reg. no.:",
        "email": "E-mail:",
        "phone": "Phone:",
        "code": "Code",
        "name": "Description",
        "quantity": "Qty.",
        "unit_price": "Unit price",
        "net": "Excl. VAT",
        "vat": "VAT",
        "vat_rate": "VAT%",
        "gross": "Price",
        "warranty": "Warr. (m)",
        "gross_total": "Total:",
        "summary": "VAT summary",
        "rounding": "Rounding:",
        "total": "Total:",
        "summary_rate": "VAT rate",
        "summary_net": "Tax base",
        "summary_vat": "VAT",
        "erasure": "Erasure code(s):",
        "identifiers": "Product identifier:",
        "signature": "Customer signature",
        "offer": "Type of service:",
        "until": "Available until",
        "mark": "Security mark",
        "page": "page",
        "page_of": "of",
        "page_count": "total:",
        "printed_by": "Printed by:",
    }
)

DATES = (
    ("issue", "2032.10.06"),
    ("supply", "2032.10.02"),
    ("due", "2032.10.21"),
    ("received", "2032.10.14"),
    ("method", "By bank card"),
)
BANK = (
    ("bank_name", "Made-up Savings Bank"),
    ("iban", "XX58000000000000000000000058"),
    ("currency", "HUF"),
    ("bic", "SAMPLE58"),
    ("account", "00000058-00000000-00005800"),
    ("reference", "70058"),
)
ORIGINAL = (
    ("original_number", "KTE-2032-31"),
    ("original_date", "17.09.2032"),
    ("reference", "70031"),
)
# How far each row stands below the one of the kind, in the order of the rows.
DATE_OFFSETS = (12, 24, 35.2, 47.2, 59.2)
BANK_OFFSETS = (91.5, 105, 118.5, 132, 145.5, 158.2)
ORIGINAL_OFFSETS = (88.5, 99.7, 112.5)
# By the number of the rows. A document without a bank account and an original invoice has only one.
DETAIL_OFFSETS = MappingProxyType(
    {
        1: (88.5,),
        len(ORIGINAL): ORIGINAL_OFFSETS,
        len(BANK): BANK_OFFSETS,
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """A row: the lines of its code and its name, and the numbers from left to right."""

    code: Lines = ("KT58",)
    name: Lines = ("Paper kite with a long tail",)
    numbers: Lines = ("2", "1 500,00", "3 000,00", "600,00", "20", "3 600,00", "24")


PRICE_CUT = MadeRow(
    code=("CUT",),
    name=("Price cut for a knot",),
    numbers=("1", "-250,00", "-250,00", "-50,00", "20", "-300,00", ""),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows."""

    words: Mapping[str, str] = field(default_factory=dict)
    number: str = " - KTE-2032-58"
    # The words behind the label of the kind, which are those of the title if it is empty.
    kind: str = ""
    seller: str = "Kites Test Ltd"
    paragraph: Lines = (
        "31 Invented Way, Third Floor on the Left, 00058 Kite Hill, {seller_registration} 5800000058, {seller_tax} 58000058-2-58, {seller_vat} XX58000058,",
        "{website} kites.example.org, {contact} kites.example.org/help, {seller_phone} +580000000058",
    )
    dates: Pairs = DATES
    # Those of the bank account, or of the original invoice.
    details: Pairs = BANK
    buyer: Lines = ("Sample Placeholder",)
    address: Lines = ("7 Made-up Road",)
    place: tuple[str, str] = ("00731", "Windy Hill")
    buyer_registration: str = "{buyer_registration} 73-00-000731"
    buyer_tax: str = "{buyer_tax} 73100731-1-73"
    buyer_vat: str = "{buyer_vat} XX73100731"
    email: str = "{email} sample@example.org"
    phone: str = "{phone} +58000000731"
    # A page break continues the table on the next page.
    rows: tuple[MadeRow | str, ...] = (MadeRow(), PRICE_CUT)
    gross_total: str = "3 300,00 HUF"
    summary_currency: str = "HUF"
    rounding: str = "0,00 HUF"
    total: str = "3 300,00 HUF"
    rates: tuple[Lines, ...] = (("20 %", "2 750,00", "550,00"),)
    payment_note: str = "First of two parts."
    erasure_codes: tuple[Lines, ...] = (("For KT58:", "SAMPLE-ERASE-58"),)
    identifiers: Lines = ("KT58: string 000058, Kite Works",)
    note: Lines = ("The hook is in the bag with the seeds.",)
    has_signature: bool = False
    # A row without a price is a heading.
    offers: tuple[Lines, ...] = (("Paper kite:",), ("- new tail", "1450,00", "2032.11.20"))
    offers_title: str = "Services that you forgot to buy"
    offers_note: str = "Ladders stay in the workshop, so bring your own."
    advertisement: Lines = ("Kite day", "Come to the hill on the first windy day.")
    terms: Lines = ("Fly the kite far from trees, and never in a storm.", "Dry it before you fold it.")
    # The part that starts on the next page: one of the blocks, "note", "offers", "advertisement" or "terms".
    moved: str = "terms"
    mark: str = "SAMPLE0MARK58"
    program: str = "{printed_by} Kite Printer 2 6.10.2032 9:05:31"
    # The number of pages is hidden text in the originals.
    has_page_count: bool = True
    extra: tuple[ExtraText, ...] = ()
    # Commands before the text of each page.
    drawing: bytes = b""


CREDIT_ROW = MadeRow(numbers=("2", "-1 500,00", "-3 000,00", "-600,00", "20", "-3 600,00", "0"))


class Pages:
    """The drawings of the pages so far, and the top edge of the next line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        """Starts the first page."""
        self.invoice = invoice
        self.drawings = [invoice.drawing]
        self.words = {**ENGLISH, **invoice.words}
        self.top: float = 0

    def start_page(self, top: float) -> None:
        """Starts a page, whose first line stands at a place."""
        self.drawings.append(self.invoice.drawing)
        self.top = top

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        """Writes a text from its left edge."""
        printed = text.format_map(self.words)
        if printed.strip():
            baseline = top + ASCENT * size
            self.drawings[-1] += draw_text(left, baseline, printed, size)

    def write_up_to(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        """Writes a text up to its right edge."""
        printed = text.format_map(self.words)
        self.write(right - measure(printed, size), top, printed, size)

    def write_around(self, middle: float, top: float, text: str, size: float = USUAL) -> None:
        """Writes a text around its middle."""
        printed = text.format_map(self.words)
        left = middle - measure(printed, size) / 2
        self.write(left, top, printed, size)

    def write_amount(self, right: float, top: float, text: str) -> None:
        """Writes an amount up to an edge, and its currency behind that."""
        amount, _, currency = text.rpartition(" ")
        self.write(right - measure(amount, USUAL), top, text)
        assert currency

    def write_header(self, top: float) -> None:
        """Writes the headers of the table, and goes to the place of the first row."""
        for word, left in HEADERS.items():
            self.write(left, top, f"{{{word}}}")
        self.write_up_to(TABLE_RIGHT, top, "{warranty}")
        self.top = top + 14.2


def measure(text: str, size: float = USUAL) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1]
    letters = [widths[letter] for letter in text]
    return sum(letters) * size / 1000


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws a document."""
    pages = Pages(invoice)
    for write in PARTS:
        write(pages)
    return _finish(pages)


def _finish(pages: Pages) -> bytes:
    """Writes the footers and the extra texts."""
    drawings = pages.drawings
    count = len(drawings)
    for page, drawing in enumerate(drawings, start=1):
        pages.drawings = [drawing]
        _write_footer(pages, page, count)
        for number, left, top, text in pages.invoice.extra:
            if number == page:
                pages.write(left, top, text)
        drawings[page - 1] = pages.drawings[0]
    return make_pdf(*drawings)


def _write_footer(pages: Pages, page: int, count: int) -> None:
    invoice = pages.invoice
    if invoice.mark:
        pages.write(19.2, 815, invoice.mark)
    pages.write(19.2, 804.5, "{mark}")
    pages.write_around(228.2, 803.2, "E", 6.9)
    pages.write_around(297.7, 804.5, f"{{page}} {page} {{page_of}}")
    if invoice.has_page_count:
        pages.write_around(297.7, 815, f"{{page_count}} {count}")
    pages.write_up_to(573.6, 804.5, invoice.program, SMALL)


def _write_top(pages: Pages) -> None:
    invoice = pages.invoice
    pages.write(167.3, 22.8, "{title}" + invoice.number, TITLE)
    pages.write(338.6, 61.9, "{subtitle}", 10.9)
    pages.write(568.4, 61.9, "-", WIDE)
    pages.write(LEFT, 77.7, "{seller}")
    pages.write(75.5, 77.7, invoice.seller)
    for place, line in enumerate(invoice.paragraph):
        pages.write(LEFT, 90.5 + LINE * place, line)


def _write_details(pages: Pages) -> None:
    invoice = pages.invoice
    start = 130.2
    pages.write(16.3, start, "{kind}")
    pages.write(VALUE_LEFT, start, invoice.kind or "{title}")
    pages.write(LEFT, start + 77.2, "{bank}")
    offsets = (*DATE_OFFSETS, *DETAIL_OFFSETS[len(invoice.details)])
    pairs = invoice.dates + invoice.details
    rows = zip(offsets, pairs, strict=True)
    for offset, (word, text) in rows:
        pages.write(LEFT, start + offset, f"{{{word}}}")
        pages.write(VALUE_LEFT, start + offset, text)


def _write_buyer(pages: Pages) -> None:
    invoice = pages.invoice
    start = 130.2
    pages.write(BUYER, start, "{buyer}")
    top = start + 17.2
    for name in invoice.buyer:
        pages.write(BUYER, top, name)
        top += LINE
    top += 5.3
    for line in invoice.address:
        pages.write(BUYER, top, line, WIDE)
        top += 15
    code, city = invoice.place
    pages.write(BUYER, top, code, WIDE)
    pages.write(358.9, top, city, WIDE)
    # A long name or address moves the rows below it.
    _write_contacts(pages, max(start, top + 17.3 - 100.5))


def _write_contacts(pages: Pages, start: float) -> None:
    invoice = pages.invoice
    pages.write(BUYER, start + 100.5, invoice.buyer_registration)
    pages.write(448.8, start + 99.7, invoice.buyer_tax)
    pages.write(449.6, start + 116.2, invoice.buyer_vat)
    pages.write(BUYER, start + 130.5, invoice.email)
    pages.write(BUYER, start + 142.5, invoice.phone)


def _write_table(pages: Pages) -> None:
    is_bank = len(pages.invoice.details) == len(BANK)
    pages.write_header(302 if is_bank else 287)
    for row in pages.invoice.rows:
        if isinstance(row, MadeRow):
            _write_row(pages, row)
        else:
            pages.start_page(0)
            pages.write_header(18.5)


def _write_row(pages: Pages, row: MadeRow) -> None:
    height = max(len(row.code), len(row.name))
    for left, lines in ((LEFT, row.code), (57, row.name)):
        for place, line in enumerate(lines):
            pages.write(left, pages.top + LINE * place, line)
    for right, number in zip(COLUMN_ENDS, row.numbers, strict=True):
        pages.write_up_to(right, pages.top, number)
    pages.top += LINE * (height - 1) + 12


def _write_totals(pages: Pages) -> None:
    invoice = pages.invoice
    pages.top += 9.8
    top = pages.top
    pages.write(LEFT, top, "{gross_total}")
    pages.write_amount(528.4, top, invoice.gross_total)
    amounts = (("rounding", invoice.rounding, 39), ("total", invoice.total, 53.2))
    for word, amount, distance in amounts:
        pages.write(407.1, top + distance, f"{{{word}}}")
        pages.write_amount(551.1, top + distance, amount)
    pages.write(19.3, top + 33.7, f"{{summary}} {invoice.summary_currency}:")
    pages.write(18.8, top + 46.5, "{summary_rate}")
    pages.write_up_to(174.5, top + 46.5, "{summary_net}")
    pages.write_up_to(246.4, top + 46.5, "{summary_vat}")
    _write_rates(pages, top)


def _write_rates(pages: Pages, top: float) -> None:
    last = top + 53.2
    for place, (rate, net, vat) in enumerate(pages.invoice.rates):
        last = top + 62.2 + 12 * place
        pages.write(18.8, last, rate)
        pages.write_up_to(175.4, last, net)
        pages.write_up_to(245, last, vat)
    pages.top = max(top + 95.8, last + 17.1)


def _write_blocks(pages: Pages) -> None:
    invoice = pages.invoice
    pages.write_up_to(576.2, pages.top, invoice.payment_note, TITLE)
    # Without blocks, the parts below them stand a little higher.
    pages.top += 31.4
    has_blocks = bool(invoice.erasure_codes or invoice.identifiers)
    if has_blocks:
        pages.top += 1
    _write_block(pages, "erasure", invoice.erasure_codes)
    _write_block(pages, "identifiers", [(line,) for line in invoice.identifiers])
    if has_blocks:
        pages.top -= 31.3
    if invoice.moved == "note":
        pages.start_page(20 - 59.5)
    end = pages.top
    for place, line in enumerate(invoice.note):
        pages.top = end + 59.5 + 14.3 * place
        pages.write(LEFT, pages.top, line)
    if invoice.has_signature:
        pages.top = end + 111
        pages.write_around(119.3, pages.top, "{signature}")


def _write_block(pages: Pages, word: str, rows: Sequence[Lines]) -> None:
    """Writes a heading with its rows, and goes to the place of the next heading."""
    if not rows:
        return
    if pages.invoice.moved == word:
        pages.start_page(20)
    pages.write(16.3, pages.top, f"{{{word}}}")
    pages.top += 10.8 - 14
    for row in rows:
        pages.top += 14
        for left, text in zip((LEFT, 137.2), row, strict=False):
            pages.write(left, pages.top, text)
    pages.top += 31.3


def _write_offers(pages: Pages) -> None:
    invoice = pages.invoice
    if not invoice.offers:
        return
    if invoice.moved == "offers":
        pages.start_page(19.9)
    else:
        pages.top += 31.4
    pages.write_around(MIDDLE, pages.top, invoice.offers_title, 11.9)
    pages.top += 15.4
    pages.write(LEFT, pages.top, "{offer}")
    pages.write_up_to(578.1, pages.top, "{until}")
    for name, *others in invoice.offers:
        pages.top += 12
        pages.write(18.4 if others else LEFT, pages.top, name)
        for right, text in zip((487.4, 579.8), others, strict=False):
            pages.write_up_to(right, pages.top, text)
    if invoice.offers_note:
        pages.top += 17.5
        pages.write_around(296, pages.top, invoice.offers_note, WIDE)


def _write_advertisement(pages: Pages) -> None:
    invoice = pages.invoice
    if not invoice.advertisement:
        return
    if invoice.moved == "advertisement":
        pages.start_page(0)
    pages.top += 17.6
    title, *lines = invoice.advertisement
    pages.write_around(MIDDLE, pages.top, title, 5.9)
    for line in lines:
        pages.top += 10
        pages.write_around(293, pages.top, line, SMALL)


def _write_terms(pages: Pages) -> None:
    invoice = pages.invoice
    if not invoice.terms:
        return
    if invoice.moved == "terms":
        pages.start_page(20)
    else:
        pages.top += 21.8
    for line in invoice.terms:
        pages.write(LEFT, pages.top, line)
        pages.top += LINE if line else 12


# From top to bottom.
PARTS = (
    _write_top,
    _write_details,
    _write_buyer,
    _write_table,
    _write_totals,
    _write_blocks,
    _write_offers,
    _write_advertisement,
    _write_terms,
)
