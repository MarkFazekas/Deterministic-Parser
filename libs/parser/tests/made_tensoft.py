"""Makes documents with the layout TenSoft, so that a test can change one thing in them.

As in the originals, all labels of a row are written before its values, and spaces stand in front of each number.
"""

from dataclasses import dataclass
from typing import NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The page, the left edge, the baseline, the text and its size.
ExtraText = tuple[int, float, float, str, float]

LEFT = 34.1
BUYER = 303.4
LARGE = 14.46
RAISED = 10.4
BOLD = 8.37
USUAL = 7.87
# From one baseline to the next.
LINE = 9.92
# The numbers of the lines at which a short address and the lines below it start.
ADDRESS = 2
FIELDS = 5
TERMS = (70.9, 148.8, 226.8, 311.9, 402.7, 510.3)
QUANTITY = 119.2
UNIT = 133.2
PRICE = 266.6
NET = 346
RATE = 351.9
VAT = 459.4
GROSS = 567.2
GROSS_LABEL = 558.7
IDENTIFIER = 283.5
TOTALS = 246.6
MIDDLE = 297.7
FOOT = 813.5
TO_TOTALS = 19.8
# From the place where the first total of a rate would be.
TO_TOTALS_WITHOUT_RATES = 5.02
# The lowest baseline of the description of an item, also of the last one, which stays with the totals.
END = 770
LAST_END = 600
PADDING = " " * 14
# The place of the last page in a list.
LAST = -1


def split(cells: str) -> Lines:
    """Splits the values of a row, such as "3.00|pcs"."""
    return tuple(cells.split("|"))


class MadeItem(NamedTuple):
    """The lines of a description and of the identifier, and the seven values below them."""

    names: Lines
    cells: Lines
    identifier: Lines = ()
    # The lines below the unit.
    more_units: Lines = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows. An empty text is not drawn."""

    title: str = "INVOICE"
    party_labels: Lines = ("Supplier:", "Customer:")
    seller_names: Lines = ("Paper Kite Test Ltd.",)
    seller_address: Lines = ("00081 Sample Town", "8 Invented Lane")
    seller_tax: str = "Tax number: 00000081-0-00"
    seller_contacts: Lines = (
        "Phone number: +00 555 0181",
        "Bank account number: 00000000-00000081-00000000",
        "IBAN number: XX-00-00000000-00000081-00000000",
        "E-mail: kites@example.com",
        "Web: kites.example.com",
    )
    buyer_names: Lines = ("Sam Placeholder  (313)",)
    buyer_address: Lines = ("00313 Pretend Town", "31 Pretend Road")
    buyer_tax: str = "Tax number: 00000313-0-00"
    term_labels: Lines = (
        *("Payment method", "Supply date", "Invoice due"),
        *("Invoice date", "Accounting supply date", "Invoice number"),
    )
    # A value on two lines has a line break.
    terms: Lines = ("Bank transfer", "2031.05.06", "2031.05.21", "2031.05.08", "2031.05.07", "473/2031")
    # Those of the other pages, if they differ.
    later_terms: Lines = ()
    header: Lines = (
        *("Product / Service description", "Quantity", "Unit", "Net unit price"),
        *("Net value", "VAT rate", "VAT value", "Gross value"),
    )
    items: tuple[MadeItem, ...] = (
        MadeItem(("Round kite",), split("3.00|pcs|1,250.00|3,750.00|20%|750.00|4,500.00"), ("Identifier: K-81",)),
        MadeItem(("Old kite string",), split("2.50|m|332.00|830.00|5%|41.50|871.50")),
    )
    rate_label: str = "Sum/Total:"
    rates: tuple[Lines, ...] = (
        split("3,750.00|20%|750.00|4,500.00"),
        split("830.00|5%|41.50|871.50"),
    )
    total_labels: Lines = ("Net invoice value:", "VAT value:", "Gross invoice value:", "Payable:")
    totals: Lines = ("4,580.00", "791.50", "5,371.50", "5,371.50 Ft")
    # An empty text is an empty line.
    note: Lines = ("For the kites of May (2031.05.01 - 2031.05.31)",)
    foot: Lines = ("Kite Program made this",)
    # Text at any place.
    extra: tuple[ExtraText, ...] = ()
    # Whether spaces stand in front of each number.
    is_padded: bool = True
    # Whether the file has the last text of a page first.
    is_reversed: bool = False


class _Pages:
    """The drawings of the pages, text by text, and the baseline of the last line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.drawings: list[list[bytes]] = [[]]
        # The place of the page to write on.
        self.page = LAST
        self.baseline: float = 0

    def write(self, left: float, baseline: float, text: str, size: float = BOLD) -> None:
        """Writes a text, if there is one."""
        if text:
            drawing = draw_text(left, baseline, text, size)
            self.drawings[self.page].append(drawing)

    def write_right(self, right: float, text: str, size: float) -> None:
        """Writes a number that ends at a place."""
        printed = f"{PADDING}{text}" if text and self.invoice.is_padded else text
        left = right - _measure(printed, size)
        self.write(left, self.baseline, printed, size)

    def write_middle(self, middle: float, baseline: float, text: str, size: float = USUAL) -> None:
        left = middle - _measure(text, size) / 2
        self.write(left, baseline, text, size)

    def write_amounts(self, cells: Lines, size: float, last: float = GROSS) -> None:
        net, rate, vat, gross = cells
        self.write_right(NET, net, size)
        self.write(RATE, self.baseline, rate, size)
        self.write_right(VAT, vat, size)
        self.write_right(last, gross, size)

    def write_columns(self, cells: Lines, size: float, last: float = GROSS) -> None:
        quantity, unit, price, *amounts = cells
        self.write_right(QUANTITY, quantity, size)
        self.write(UNIT, self.baseline, unit, size)
        self.write_right(PRICE, price, size)
        self.write_amounts(tuple(amounts), size, last)

    def write_box(self, left: float, names: Lines, address: Lines, others: Lines) -> int:
        """Writes the lines below the label of a box, and returns the number of the line below the last one."""
        first = 80.6
        for place, name in enumerate(names):
            self.write(left, first + place * LINE, name)
        start = max(ADDRESS, len(names))
        for place, line in enumerate(address, start=start):
            self.write(left, first + place * LINE, line)
        printed = list(filter(None, others))
        start = max(FIELDS, start + len(address))
        for place, line in enumerate(printed, start=start):
            # Only the tax number is bold.
            size = BOLD if line == others[0] else USUAL
            self.write(left, first + place * LINE, line, size)
        return start + len(printed)

    def write_head(self) -> None:
        """Writes the row of the dates and the header of the table, which each page has."""
        invoice = self.invoice
        for middle, label in zip(TERMS, invoice.term_labels, strict=True):
            self.write_middle(middle, self.baseline, label)
        printed = invoice.later_terms if len(self.drawings) > 1 else ()
        terms = [term.split("\n") for term in printed or invoice.terms]
        for middle, lines in zip(TERMS, terms, strict=True):
            size = RAISED if middle == TERMS[-1] else BOLD
            for place, line in enumerate(lines, start=1):
                self.write_middle(middle, self.baseline + place * LINE, line, size)
        self.baseline += max(map(len, terms)) * LINE + 14.8
        self.write(LEFT, self.baseline, invoice.header[0])
        self.baseline += LINE
        self.write_header(invoice.header[1:])
        self.baseline += 24.6

    def write_header(self, labels: Lines) -> None:
        places = (QUANTITY, UNIT, PRICE, NET, RATE, VAT, GROSS_LABEL)
        for place, label in zip(places, labels, strict=True):
            # The two others start at their places.
            width = 0 if place in {UNIT, RATE} else _measure(label, BOLD)
            self.write(place - width, self.baseline, label)

    def start_page(self) -> None:
        self.drawings.append([])
        self.baseline = 45.7
        self.write_head()


def _measure(text: str, size: float) -> float:
    """Measures the width of a text. The fonts of the document have none for the euro sign."""
    return measure(text.replace("€", ""), size)


def make_invoice(invoice: MadeInvoice, *order: int) -> bytes:
    """Draws a document, or only some of its pages, by their numbers from 1 on."""
    pages = _Pages(invoice)
    _write_top(pages)
    _write_items(pages)
    _write_closing(pages)
    _write_feet(pages)
    for page, left, baseline, text, size in invoice.extra:
        pages.page = page - 1
        pages.write(left, baseline, text, size)
    if invoice.is_reversed:
        for parts in pages.drawings:
            parts.reverse()
    drawings = list(map(b"".join, pages.drawings))
    chosen = [drawings[number - 1] for number in order]
    return make_pdf(*(chosen or drawings))


def _write_feet(pages: _Pages) -> None:
    for page, _ in enumerate(pages.drawings):
        pages.page = page
        for place, line in enumerate(reversed(pages.invoice.foot)):
            pages.write_middle(MIDDLE, FOOT - place * LINE, line)


def _write_top(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.write_middle(298, 51.2, invoice.title, LARGE)
    for left, label in zip((LEFT, BUYER), invoice.party_labels, strict=True):
        pages.write(left, 65.9, label)
    contacts = (invoice.seller_tax, *invoice.seller_contacts)
    seller = pages.write_box(LEFT, invoice.seller_names, invoice.seller_address, contacts)
    buyer = pages.write_box(BUYER, invoice.buyer_names, invoice.buyer_address, (invoice.buyer_tax,))
    last = max(11, seller, buyer) + 1
    pages.baseline = 80.6 + LINE * last
    pages.write_head()


def _write_items(pages: _Pages) -> None:
    """Writes the items, which are never broken over two pages."""
    items = pages.invoice.items
    for number, item in enumerate(items, start=1):
        end = LAST_END if number == len(items) else END
        if pages.baseline > end:
            pages.start_page()
        for place, name in enumerate(item.names):
            pages.write(LEFT, pages.baseline + place * LINE, name)
        for place, part in enumerate(item.identifier):
            pages.write(IDENTIFIER, pages.baseline + place * LINE, part)
        count = max(len(item.names), len(item.identifier))
        pages.baseline += LINE * count
        pages.write_columns(item.cells, USUAL)
        for unit in item.more_units:
            pages.baseline += LINE
            pages.write(UNIT, pages.baseline, unit, USUAL)
        pages.baseline += LINE


def _write_closing(pages: _Pages) -> None:
    invoice = pages.invoice
    pages.baseline += 14.8 - LINE
    for rate in invoice.rates:
        pages.write(LEFT, pages.baseline, invoice.rate_label)
        pages.write_amounts(rate, BOLD)
        pages.baseline += LINE
    # Without an item, they stand a little higher.
    pages.baseline += TO_TOTALS - LINE if invoice.rates else TO_TOTALS_WITHOUT_RATES
    totals = zip(invoice.total_labels, invoice.totals, strict=True)
    for place, (label, amount) in enumerate(totals):
        size = BOLD
        if place == len(TERMS) // 2:
            size = RAISED
            pages.baseline += 30.1 - LINE
        pages.write(TOTALS, pages.baseline, label if amount else "", size)
        pages.write_right(GROSS, amount, size)
        pages.baseline += LINE
    pages.baseline += 19.8 - LINE
    for line in invoice.note:
        pages.write(LEFT, pages.baseline, line)
        pages.baseline += LINE
