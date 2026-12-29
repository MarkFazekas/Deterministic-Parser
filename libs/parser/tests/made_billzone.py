"""Makes documents with the layout of billzone, so that a test can change one thing in them."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from string import ascii_lowercase
from types import MappingProxyType

from made_pdfs import draw_text, make_pdf
from pdfminer.fontmetrics import FONT_METRICS

Lines = tuple[str, ...]
# The two wordings of each label.
Words = Mapping[str, tuple[str, str]]
Sizes = tuple[float, float]
# The page, the left edge, the baseline, the text and its size.
ExtraText = tuple[int, float, float, str, float]

# The font of the layout is narrower than the one of the tests, whose letters are therefore pressed together.
SCALE = 0.82
TITLE = 19.3
SELLER = 13.1
TOTAL = 10.55
ISSUER = 9.7
BUYER = 8.85
USUAL = 7.9
TABLE = 7
FOOTER = 6.05
SECOND = 6.1
TINY = 5.1
# The gap between the two wordings of a label, as a part of the font size.
GAP = 0.23
PAGE_BREAK = "\f"

RIGHT = 571.8
ITEM_ENDS = (228.2, 292.2, 354.2, 420.2, 455.7, 511, 573.2)
SUM_ENDS = (457.5, 517.8, 580.4)
RATE_ENDS = (390.7, *SUM_ENDS)
CURRENCY_ENDS = (354.2, 420.2, 511, 573.3)

# The two wordings of each label. A test may change them.
WORDS: Words = MappingProxyType(
    {
        "title": ("Invoice", "e-Invoice"),
        "issuer": ("Issuer", "Seller"),
        "payment": ("Payment Information", "Details of payment"),
        "customer": ("Customer", "Buyer"),
        "tax_number": ("VAT registration No. / Group identification No.", "Tax number / Group number"),
        "vat_id": ("EU VAT number", "Community tax ID"),
        "code": ("Partner code", "Buyer code"),
        "number": ("Invoice No.", "Document no."),
        "issue": ("Invoice date", "Issued on"),
        "supply": ("Delivery date", "Date of fulfilment"),
        "due": ("Payment due", "Payment deadline"),
        "description": ("Description", "Item name"),
        "quantity": ("Quantity", "How many"),
        "unit": ("UOM", "Quantity unit"),
        "unit_price": ("Unit price", "Net unit price"),
        "net": ("Amount", "Net value"),
        "vat": ("VAT", "Tax"),
        "vat_amount": ("VAT amount", "Tax value"),
        "gross": ("Gross amount", "Gross value"),
        "rate": ("VAT rate", "Tax rate"),
        "basis": ("VAT basis", "Tax basis"),
        "rate_gross": ("Gross amount", "Invoice value"),
        "sums": ("Sum", "Altogether"),
        "total": ("Invoice total", "Final amount payable"),
        "provider": ("Service provider", "Contractor"),
    }
)
# The second wordings in a language that the schema does not know.
FOREIGN: Mapping[str, str] = MappingProxyType(
    dict(zip(WORDS, map("Ord{}".format, ascii_lowercase), strict=False)),
)
ITEM_HEADERS = ("quantity", "unit", "unit_price", "net", "vat", "vat_amount", "gross")
RATE_HEADERS = ("rate", "basis", "vat_amount", "rate_gross")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """An item: the lines of its name, and the numbers from left to right."""

    name: Lines = ("Garden gnome",)
    # A line break inside a number puts its rest on the next line.
    numbers: Lines = ("2", "pcs", "1,370.00", "2,740.00", "20% (G1)", "548.00", "3,288.00")


STAKE = MadeRow(
    name=("Wooden stake",),
    numbers=("3", "pcs", "145.50", "436.50", "5% (G2)", "21.83", "458.33"),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows."""

    # Instead of the usual wordings of a label.
    words: Words = field(default_factory=dict)
    seller: Lines = ("Gnomes Test Ltd",)
    address: Lines = ("70007 Invented Town,", "7 Made-up Way")
    # The website and the numbers of the seller.
    codes: Lines = ("gnomes.example.com", "70000007-7-77", "EX70000007")
    bank: Lines = ("CARD - Made-up Bank", "70000007-70000070", "EX77 7000 0070 7000 0070", "GARDEN77")
    # The footer repeats the lines above. A test may replace all lines in its middle.
    footer: Lines | None = None
    provider: str = "gnome-billing.example.com"
    footer_number: str = "7.1.4"
    buyer: Lines = ("Kim Placeholder",)
    buyer_address: Lines = ("90009 Test Village", "9 Example Road")
    customer: tuple[tuple[str, str], ...] = (
        ("tax_number", "90000009-9-99"),
        ("vat_id", "EX90000009"),
        ("code", "G-909"),
    )
    details: tuple[tuple[str, str], ...] = (
        ("number", "GN-2031-07"),
        ("issue", "2031. Feb 04."),
        ("supply", "2031. Feb 03."),
        ("due", "2031. Feb 18."),
    )
    # A page break continues the table on the next page, or puts the sums there.
    rows: tuple[MadeRow | str, ...] = (MadeRow(), STAKE)
    # An empty line is an empty paragraph.
    comment: Lines = ()
    rates: tuple[Lines, ...] = (("20% (G1)", "2,740", "548", "3,288"), ("5% (G2)", "437", "22", "459"))
    sums: Lines = ("3,177", "570", "3,747")
    total: str = "3,747 HUF"
    currency: str = "HUF"
    # From one baseline to the next. The browser rounds both, so they differ from document to document.
    name_step: float = 6.7
    # From the top of the last name to that of the comment.
    comment_distance: float = 22.3
    # How far long amounts move the columns beside the names to the left.
    shift: float = 0
    # How much further down than usual the sums start.
    sums_shift: float = 0
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the baseline of the last line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.words = {**WORDS, **invoice.words}
        self.drawings: list[bytes] = []
        self.baseline: float = 0
        self.start_page()

    def start_page(self) -> None:
        self.drawings.append(b"%g Tz " % (100 * SCALE))

    def write(self, left: float, baseline: float, text: str, size: float = USUAL) -> None:
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, baseline: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), baseline, text, size)

    def write_label(self, left: float, baseline: float, name: str, sizes: Sizes = (USUAL, SECOND)) -> float:
        """Writes both wordings of a label behind each other, and returns where they end."""
        size, small = sizes
        first, second = self.words[name]
        self.write(left, baseline, first, size)
        left += measure(first, size) + GAP * size
        if second:
            self.write(left, baseline, f"/ {second}", small)
        return left + measure(f"/ {second}", small)

    def write_label_up_to(self, right: float, baseline: float, name: str, sizes: Sizes) -> None:
        size, small = sizes
        first, second = self.words[name]
        right -= measure(first, size) + GAP * size
        right -= measure(f"/ {second}", small)
        self.write_label(right, baseline, name, sizes)

    def write_headers(self, names: Lines, ends: tuple[float, ...]) -> None:
        """Writes the headers of columns, with the second wording below each."""
        for name, end in zip(names, ends, strict=True):
            first, second = self.words[name]
            self.write_up_to(end, self.baseline, first, TABLE)
            self.write_up_to(end, self.baseline + 9.7, second, TINY)

    def write_currencies(self, ends: tuple[float, ...]) -> None:
        currency = f"({self.invoice.currency})"
        for end in ends:
            self.write_up_to(end, self.baseline + 21, currency, TABLE)


def measure(text: str, size: float) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1]
    letters = [widths[letter] for letter in text]
    return sum(letters) * size * SCALE / 1000


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws a document."""
    pages = _Pages(invoice)
    _write_seller(pages)
    _write_customer(pages)
    _write_details(pages)
    _write_table(pages)
    _write_sums(pages)
    numbered = enumerate(pages.drawings, start=1)
    drawings = [drawing + _draw_end(invoice, page) for page, drawing in numbered]
    return make_pdf(*drawings)


def _write_seller(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.write_label(25.5, 62, "title", (TITLE, 17.5))
    pages.write_label_up_to(570, 65.8, "issuer", (ISSUER, USUAL))
    baseline = 81.3
    for line in invoice.seller:
        pages.write_up_to(RIGHT, baseline, line, SELLER)
        baseline += 14.2
    baseline += 8.4
    for line in invoice.address:
        pages.write_up_to(RIGHT, baseline, line, TABLE)
        baseline += 12
    baseline += 0.9
    for line in invoice.codes:
        pages.write_up_to(RIGHT, baseline, line)
        baseline += 12.9
    if not invoice.bank:
        return
    pages.write_label_up_to(572.4, baseline + 0.5, "payment", (USUAL, SECOND))
    baseline += 11.3
    for line in invoice.bank:
        pages.write_up_to(RIGHT, baseline, line)
        baseline += 13


def _write_customer(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.write_label(22.5, 232.4, "customer")
    baseline = 245.4
    for line in invoice.buyer:
        pages.write(22.5, baseline, line, BUYER)
        baseline += 12.7
    baseline += 3.3
    for line in invoice.buyer_address:
        pages.write(22.5, baseline, line)
        baseline += 13
    for name, number in invoice.customer:
        pages.write_label(22.5, baseline, name)
        pages.write_up_to(311.6, baseline - 1.4, number)
        baseline += 13


def _write_details(pages: _Pages) -> None:
    baseline = 232.4
    for name, number in pages.invoice.details:
        pages.write_label(322.5, baseline, name)
        pages.write_up_to(572.5, baseline - 1.4, number)
        baseline += 13


def _move(pages: _Pages, ends: tuple[float, ...]) -> tuple[float, ...]:
    """Moves the edges of all columns but the last one."""
    *others, last = ends
    return *(end - pages.invoice.shift for end in others), last


def _write_header(pages: _Pages, baseline: float) -> None:
    pages.baseline = baseline
    name, second = pages.words["description"]
    pages.write(21.7, baseline, name, TABLE)
    pages.write(21.7, baseline + 9.7, second, TINY)
    pages.write_headers(ITEM_HEADERS, _move(pages, ITEM_ENDS))
    pages.write_currencies(_move(pages, CURRENCY_ENDS))
    # Of the name above the first row.
    pages.baseline += 20.8


def _write_table(pages: _Pages) -> None:
    _write_header(pages, 332.2)
    rows = pages.invoice.rows
    for place, row in enumerate(rows, start=1):
        if isinstance(row, MadeRow):
            _write_row(pages, row)
            continue
        pages.start_page()
        if place < len(rows):
            _write_header(pages, 40.4)
        else:
            # The place of the sums at the top of a page is measured from here.
            pages.baseline = 13.5
    # The letters of the comment are larger, so its baseline is lower.
    distance = pages.invoice.comment_distance + 0.7
    for line in pages.invoice.comment:
        pages.baseline += distance
        pages.write(21.5, pages.baseline, line)
        distance = 12


def _write_row(pages: _Pages, row: MadeRow) -> None:
    baseline = pages.baseline + 11.8
    ends = _move(pages, ITEM_ENDS)
    for end, number in zip(ends, row.numbers, strict=True):
        for place, part in enumerate(number.split("\n")):
            pages.write_up_to(end, baseline + 7.5 * place, part, TABLE)
    baseline += 1.6
    for line in row.name:
        pages.write(21.7, baseline, line, TABLE)
        pages.baseline = baseline
        baseline += pages.invoice.name_step


def _write_sums(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.baseline += 23.1 + invoice.sums_shift
    header_ends = (392.2, *RATE_ENDS[1:])
    pages.write_headers(RATE_HEADERS, header_ends)
    pages.write_currencies(RATE_ENDS[1:])
    baseline = pages.baseline + 36
    for rate in invoice.rates:
        for end, number in zip(RATE_ENDS, rate, strict=True):
            pages.write_up_to(end, baseline, number, TABLE)
        baseline += 14.3
    baseline += 3.2 if invoice.rates else -1.5
    for end, number in zip(SUM_ENDS, invoice.sums, strict=True):
        pages.write_up_to(end, baseline, number, TABLE)
    pages.write_label_up_to(390.7, baseline + 1.6, "sums", (TABLE, TINY))
    pages.write_label(347.8, baseline + 16.8, "total")
    pages.write_up_to(578.6, baseline + 17.4, invoice.total, TOTAL)


def _draw_end(invoice: MadeInvoice, page: int) -> bytes:
    """Draws the footer of a page and the extra texts."""
    pages = _Pages(invoice)
    baseline = 777.8
    for line in _list_footer(invoice):
        half = measure(line, FOOTER) / 2
        pages.write(298.4 - half, baseline, line, FOOTER)
        baseline += 9.75
    if invoice.provider:
        end = pages.write_label(18.75, 779.4, "provider", (TABLE, TINY))
        pages.write(end + GAP * TABLE, 779.4, invoice.provider, TABLE)
    pages.write_label(18.75, 800.1, "issuer", (TABLE, TINY))
    pages.write(18.75, 819.6, invoice.footer_number, TINY)
    for number, left, below, text, size in invoice.extra:
        if number == page:
            pages.write(left, below, text, size)
    return pages.drawings[0]


def _list_footer(invoice: MadeInvoice) -> Lines:
    if invoice.footer is not None:
        return invoice.footer
    lines = [*invoice.seller, " ".join(invoice.address)]
    lines += [f"{code};" for code in invoice.codes if "." in code]
    if len(invoice.bank) > 1:
        method, account, iban, swift = invoice.bank
        _, _, name = method.partition(" - ")
        lines.append(f"{name}; {account}; IBAN: {iban}; SWIFT: {swift};")
    return tuple(filter(None, lines))
