"""Makes documents with the layout Innvoice, so that a test can change one thing in them."""

from dataclasses import dataclass
from typing import NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The page, the left edge, the top, the text and its size.
ExtraText = tuple[int, float, float, str, float]

LEFT = 55.4
BUYER = 310.1
INDENTED = 57.4
NOTES = 29.3
RIGHT = 539.9
TITLE_MIDDLE = 308.8
NUMBER_MIDDLE = 475.6
LARGE = 18
NAME = 12
FOOT = 10
USUAL = 8
# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
# The place of the last page in a list.
LAST = -1
TERMS = (LEFT, 180.3, 305.1, 430)
COLUMNS = (LEFT, 205.3, 255.2, 305.2, 355.1, 405.1, 455, 504.9)
CELLS = (246.9, 296.9, 346.8, 396.8, 446.7, 496.7, RIGHT)
SUMMARY = (285.1, 370, 455, RIGHT)
RATES = (291.9, 376.8, 461.7, RIGHT)
FOOT_TOP = 816.1
# The lowest top of the first line of an item.
END = 745
# The lowest top of the header of a summary.
SUMMARY_END = 600


def split(cells: str) -> Lines:
    """Splits the values of a row, such as "3|pcs"."""
    return tuple(cells.split("|"))


class MadeItem(NamedTuple):
    """The lines of a description and of the note below it, and the seven values beside the first one."""

    names: Lines
    cells: Lines
    notes: Lines = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What a document shows. An empty text is not drawn."""

    title: Lines = ("ELECTRONIC", "INVOICE")
    number_label: str = "Number"
    number: str = "2031/000473"
    seller_names: Lines = ("Paper Lantern Test Ltd.",)
    seller_address: Lines = ("Sample Town", "8 Invented Lane", "00081")
    seller_details: Lines = (
        "Tax number: 00000081-0-00",
        "EU tax number: XX00000081",
        "Bank account number: XX00 00000000-00000081-00000000",
    )
    buyer_names: Lines = ("Sam Placeholder",)
    buyer_address: Lines = ("Pretend Town", "31 Pretend Road", "00313")
    buyer_details: Lines = ("Tax number: 00000313-0-00",)
    term_labels: Lines = ("Payment method", "Invoice date", "Date of supply", "Payment due")
    terms: Lines = ("bank transfer", "2031.05.08.", "2031.05.06.", "2031.05.21.")
    # A label that is broken has its second line behind a slash.
    header: Lines = (
        *("Description", "Quantity", "Unit", "Unit price"),
        *("Net/value", "VAT", "VAT/value", "Gross/value"),
    )
    items: tuple[MadeItem, ...] = (
        MadeItem(
            ("Round lantern with a", "very long string"),
            split("3|pcs|1 250,00|3 750|20 %|750|4 500"),
            ("in red", "or in green"),
        ),
        MadeItem(("Old lantern",), split("1|pcs|830,00|830|0% - MGN|0|830")),
    )
    summary: Lines = ("VAT", "Net value", "VAT value", "Gross value")
    rates: tuple[Lines, ...] = (
        ("20 %", "3 750 Ft", "750 Ft", "4 500 Ft"),
        ("0% - MGN", "830 Ft", "0 Ft", "830 Ft"),
    )
    total: Lines = ("Total", "4 580 Ft", "750 Ft", "5 330 Ft")
    payable: str = "Payable"
    amount: str = "5 330 Ft"
    words: str = "five thousand three hundred thirty"
    # An empty text is an empty line.
    notes: Lines = ("0% - MGN: Margin scheme", "Issued on the basis of proforma 730000473.", "", "PAID!")
    program: str = "Lantern Program made this"
    foot_number: str = "2031/000473"
    page_number: str = "{page}/{count}"
    # The numbers of the pages whose table has no header.
    pages_without_header: tuple[int, ...] = ()
    # Text at any place.
    extra: tuple[ExtraText, ...] = ()
    # A sentence that nobody can see, on the last page.
    hidden: str = ""
    # Whether the file has the last text of a page first.
    is_reversed: bool = False


class _Pages:
    """The drawings of the pages, text by text, and the top of the last line."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.invoice = invoice
        self.drawings: list[list[bytes]] = [[]]
        # The place of the page to write on.
        self.page = LAST
        self.top: float = 0

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        """Writes a text, if there is one."""
        if text:
            baseline = top + ASCENT * size
            drawing = draw_text(left, baseline, text, size)
            self.drawings[self.page].append(drawing)

    def write_right(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        left = right - measure(text, size)
        self.write(left, top, text, size)

    def write_middle(self, middle: float, top: float, text: str, size: float = USUAL) -> None:
        left = middle - measure(text, size) / 2
        self.write(left, top, text, size)

    def write_row(self, rights: tuple[float, ...], texts: Lines) -> None:
        for right, text in zip(rights, texts, strict=True):
            self.write_right(right, self.top, text)

    def write_text(self, lines: Lines) -> None:
        """Writes the lines of a description or a note, of which only the first one is indented."""
        for place, line in enumerate(lines):
            self.top += 8.65 if place else 0
            self.write(LEFT if place else INDENTED, self.top, line)

    def write_header(self) -> None:
        """Writes the labels of the columns, or leaves their place empty."""
        is_missing = len(self.drawings) in self.invoice.pages_without_header
        for left, label in zip(COLUMNS, self.invoice.header, strict=True):
            first, _, second = label.partition("/")
            self.write(left, self.top, "" if is_missing else first)
            self.write(left, self.top + 8.7, "" if is_missing else second)
        self.top += 34.7

    def write_box(self, left: float, names: Lines, address: Lines, details: Lines) -> float:
        """Writes the lines of a box and returns the top of the last one."""
        top = 129.3 - 12.8
        for name in names:
            top += 12.8
            self.write(left, top, name, NAME)
        for place, line in enumerate(address):
            top += 11.25 if place else 11.6
            self.write(left, top, line)
        for place, detail in enumerate(details):
            top += 11.25 if place else 22.1
            self.write(left, top, detail)
        return top


def make_invoice(invoice: MadeInvoice, *order: int) -> bytes:
    """Draws a document, or only some of its pages, by their numbers from 1 on."""
    pages = _Pages(invoice)
    _write_top(pages)
    _write_items(pages)
    _write_summary(pages)
    _write_feet(pages)
    for page, left, top, text, size in invoice.extra:
        pages.page = page - 1
        pages.write(left, top, text, size)
    if invoice.hidden:
        hidden = draw_text(0, 840.7, invoice.hidden, 1)
        pages.drawings[LAST].append(b"q 3 Tr %b Q " % hidden)
    if invoice.is_reversed:
        for parts in pages.drawings:
            parts.reverse()
    drawings = list(map(b"".join, pages.drawings))
    chosen = [drawings[number - 1] for number in order]
    return make_pdf(*(chosen or drawings))


def _write_feet(pages: _Pages) -> None:
    invoice = pages.invoice
    count = len(pages.drawings)
    for page in range(count):
        page_number = invoice.page_number.format(page=page + 1, count=count)
        pages.page = page
        pages.write(50.2, FOOT_TOP, invoice.program, FOOT)
        pages.write_right(482, FOOT_TOP, invoice.foot_number, FOOT)
        pages.write(500.5, FOOT_TOP, page_number, FOOT)


def _write_top(pages: _Pages) -> None:
    invoice = pages.invoice
    for top, line in zip((59, 78.4), invoice.title, strict=False):
        pages.write_middle(TITLE_MIDDLE, top, line, LARGE)
    pages.write_middle(NUMBER_MIDDLE, 75.1, invoice.number_label)
    pages.write_middle(NUMBER_MIDDLE, 87.7, invoice.number, LARGE)
    seller = pages.write_box(LEFT, invoice.seller_names, invoice.seller_address, invoice.seller_details)
    buyer = pages.write_box(BUYER, invoice.buyer_names, invoice.buyer_address, invoice.buyer_details)
    pages.top = max(258.7, seller + 50, buyer + 50)
    for texts in (invoice.term_labels, invoice.terms):
        for left, text in zip(TERMS, texts, strict=True):
            pages.write(left, pages.top, text)
        pages.top += 23 if texts == invoice.term_labels else 37.8
    pages.write_header()


def _write_items(pages: _Pages) -> None:
    """Writes the items, which are never broken over two pages."""
    for item in pages.invoice.items:
        if pages.top > END:
            pages.drawings.append([])
            pages.top = 53.5
            pages.write_header()
        pages.write_row(CELLS, item.cells)
        pages.write_text(item.names)
        if item.notes:
            pages.top += 11.2
            pages.write_text(item.notes)
        pages.top += 19.6 if item.notes else 28.5
    pages.top += 35.7


def _write_summary(pages: _Pages) -> None:
    invoice = pages.invoice
    if pages.top > SUMMARY_END:
        pages.drawings.append([])
        pages.top = 82
    pages.write_row(SUMMARY, invoice.summary)
    pages.top += 16.3 if invoice.rates else 0.9
    for rate in invoice.rates:
        pages.write_row(RATES, rate)
        pages.top += 14.7
    pages.top += 7.7 if invoice.rates else 22.4
    label, *amounts = invoice.total
    pages.write(LEFT, pages.top, label)
    pages.write_row(SUMMARY[1:], tuple(amounts))
    pages.top += 37.1
    pages.write_right(RIGHT, pages.top, invoice.payable)
    pages.write_right(RIGHT, pages.top + 18.7, invoice.amount, LARGE)
    pages.write_right(RIGHT, pages.top + 44.6, invoice.words)
    pages.top += 75.2
    for note in invoice.notes:
        pages.write(NOTES, pages.top, note)
        pages.top += 8.65
