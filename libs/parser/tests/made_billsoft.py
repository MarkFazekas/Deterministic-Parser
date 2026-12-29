"""Makes documents with the layout Billsoft, so that a test can change one thing in them."""

from dataclasses import dataclass
from itertools import zip_longest
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

if TYPE_CHECKING:
    from collections.abc import Mapping

Lines = tuple[str, ...]
# The page, the left edge, the top, the text and its size.
ExtraText = tuple[int, float, float, str, float]

SELLER = 49.1
BUYER = 316.6
ITEM = 46.05
FOOT = 42.5
MIDDLE = 297.7
TITLE = 14.4
NAME = 9.82
ADDRESS = 9.16
WORDS = 8.5
USUAL = 7.85
DETAIL = 6.54
BOX_LABEL = 5.24
# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
TERMS = (100, 203.3, 295.7, 388, 493.3)
COLUMNS = (90.9, 174, 253.1, 329.2, 395.1, 454.5, 516.3)
SUMMARY = (299.2, 407.8, 455.8, 512.8)
FOOT_TOP = 792.8
# The lowest top of a row of numbers.
END = 765
# The distance to a line depends on its size and that of the line above it.
IN_BOX: Mapping[tuple[float, float], float] = MappingProxyType(
    {
        (BOX_LABEL, NAME): 12.8,
        (BOX_LABEL, ADDRESS): 11.3,
        (BOX_LABEL, DETAIL): 7.3,
        (NAME, NAME): 12,
        (NAME, ADDRESS): 16.2,
        (NAME, DETAIL): 12.3,
        (ADDRESS, ADDRESS): 10.5,
        (ADDRESS, DETAIL): 18.1,
        (DETAIL, DETAIL): 10,
    }
)


def split(cells: str) -> Lines:
    """Splits the values of a row, such as "1.00 pcs|0 %"."""
    return tuple(cells.split("|"))


class MadeItem(NamedTuple):
    """The lines of a description and of the note below it, and the seven values below them."""

    names: Lines
    cells: Lines
    notes: Lines = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What one copy of a document shows. An empty text is not drawn."""

    title: str = "Invoice"
    copy_note: str = "Certified copy, identical to the original in every way"
    seller: str = "Document issuer"
    seller_names: Lines = ("Enamel Kettle Test Ltd.",)
    seller_address: Lines = ("00081 Sample Town, 8 Invented Lane",)
    seller_details: Lines = (
        "Tax number: 00000081-0-00",
        "Bank account number: 00000000-00000081-00000000 (Pretend Bank)",
        "E-mail: kettles@example.org",
    )
    buyer: str = "Customer"
    buyer_names: Lines = ("Sam Placeholder",)
    buyer_address: Lines = ("00313 Pretend Town, 31 Pretend Road",)
    buyer_details: Lines = ("Tax number: 00000313-0-00",)
    terms: Lines = ("Payment method", "Issued", "Supplied", "Due date", "NUMBER")
    term_cells: Lines = ("Cash", "2031-05-08", "2031-05-06", "2031-05-21", "CK/2031-000017")
    header: Lines = ("Quantity", "Disc. %", "Unit price", "Net", "VAT %", "VAT", "Gross")
    items: tuple[MadeItem, ...] = (
        MadeItem(
            ("Enamel kettle (Goods / service: 00.73.11)",),
            ("3.00 pcs", "10 %", "1 250.00", "3 375", "20 %", "675", "4 050 Ft"),
        ),
        MadeItem(("Old spout",), split("1.00 job|0 %|830.00|830|MGN|0|830 Ft"), ("It has a dent.",)),
    )
    summary: Lines = ("VAT %", "Net", "VAT", "Gross")
    groups: tuple[Lines, ...] = (("20 %", "3 375", "675", "4 050 Ft"), ("MGN (Margin scheme)", "830", "0", "830 Ft"))
    total: Lines = ("Total", "4 205", "675", "4 880 Ft")
    payable: str = "Total amount payable: 4 880 Ft"
    words: str = "say Four thousand eight hundred eighty 00/100"
    closing: str = ""
    number: str = "CK/2031-000017"
    # What each copy says about itself.
    copies: Lines = ("Copy 1, issued in 2 copies", "Copy 2 (duplicate), issued in 2 copies")
    program: str = "Sample Program"
    program_note: str = "Made for a test"
    page_number: str = "{page} / {count}"
    # Text at any place of a copy.
    extra: tuple[ExtraText, ...] = ()


class _Copy:
    """The drawings of the pages of one copy, and the top of the last line."""

    def __init__(self, invoice: MadeInvoice, number: int) -> None:
        self.invoice = invoice
        self.number = number
        self.drawings: list[bytes] = []
        self.page = 0
        self.top: float = 0
        self.start()

    def start(self, *, has_items: bool = True) -> None:
        """Starts a page with everything that each page has. Only one with items has their header."""
        invoice = self.invoice
        self.page = len(self.drawings)
        self.drawings.append(b"")
        self.write_middle(28.9, MIDDLE, invoice.title, TITLE)
        if self.number:
            self.write_middle(46.6, MIDDLE, invoice.copy_note)
        seller = (invoice.seller, invoice.seller_names, invoice.seller_address, invoice.seller_details)
        buyer = (invoice.buyer, invoice.buyer_names, invoice.buyer_address, invoice.buyer_details)
        end = self._write_box(SELLER, *seller)
        other_end = self._write_box(BUYER, *buyer)
        self.top = max(end, other_end) + 25
        self.write_row(TERMS, invoice.terms)
        if any(invoice.term_cells):
            self.top += 9.4
            self.write_row(TERMS, invoice.term_cells)
            self.top += 30.2
        else:
            self.top += 39.6
        if has_items:
            self.write_row(COLUMNS, invoice.header)

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        if text:
            baseline = top + ASCENT * size
            self.drawings[self.page] += draw_text(left, baseline, text, size)

    def write_middle(self, top: float, middle: float, text: str, size: float = USUAL) -> None:
        left = middle - measure(text, size) / 2
        self.write(left, top, text, size)

    def write_right(self, top: float, right: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), top, text, size)

    def write_row(self, middles: tuple[float, ...], texts: Lines) -> None:
        for middle, text in zip(middles, texts, strict=True):
            self.write_middle(self.top, middle, text)

    def _write_box(self, left: float, label: str, names: Lines, address: Lines, details: Lines) -> float:
        top, above = 85.5, BOX_LABEL
        self.write(left, top, label, BOX_LABEL)
        sizes = (NAME, ADDRESS, DETAIL)
        for size, lines in zip(sizes, (names, address, details), strict=True):
            for line in lines:
                top += IN_BOX[above, size]
                above = size
                self.write(left, top, line, size)
        return top


def make_invoice(*copies: MadeInvoice) -> bytes:
    """Draws the copies of a document. If there is only one text for all of them, each is drawn from it."""
    # The last one stands for all copies that are not given.
    drawings: list[bytes] = []
    texts, last = copies[0].copies, copies[-1]
    printed = zip_longest(texts, copies, fillvalue=last)
    invoices = [invoice for _, invoice in printed]
    for number, invoice in enumerate(invoices):
        drawings.extend(_draw_copy(invoice, number))
    return make_pdf(*drawings)


def make_pages(invoice: MadeInvoice, *order: int) -> bytes:
    """Draws only some pages of a document with two copies, by their numbers in the file from 1 on."""
    first = _draw_copy(invoice, 0)
    drawings = (*first, *_draw_copy(invoice, 1))
    return make_pdf(*(drawings[place - 1] for place in order))


def _draw_copy(invoice: MadeInvoice, number: int) -> list[bytes]:
    pages = _Copy(invoice, number)
    distance = _write_items(pages)
    _write_summary(pages, distance)
    page_count = len(pages.drawings)
    for page in range(1, page_count + 1):
        pages.page = page - 1
        _write_foot(pages, invoice.page_number.format(page=page, count=page_count))
        for place, left, top, text, size in invoice.extra:
            if place == page:
                pages.write(left, top, text, size)
    return pages.drawings


def _write_items(pages: _Copy) -> float:
    """Writes the items, which are never broken over two pages, and returns the distance to the summary."""
    distance: float = 17
    for item in pages.invoice.items:
        lines = _list_steps(item, distance)
        height = 13.5 + sum(step for step, _ in lines)
        if pages.top + height > END:
            pages.start()
            lines = _list_steps(item, 17)
        for step, line in lines:
            pages.top += step
            pages.write(ITEM, pages.top, line)
        pages.top += 13.5
        pages.write_row(COLUMNS, item.cells)
        distance = 13.5
    return 25.9 if pages.invoice.items else 29.25


def _list_steps(item: MadeItem, distance: float) -> list[tuple[float, str]]:
    """Lists the lines of an item, each with its distance from the line above."""
    lines = (*item.names, *item.notes)
    steps = [(9.4, line) for line in lines]
    steps[0] = (distance, item.names[0])
    if item.notes:
        steps[len(item.names)] = (16, item.notes[0])
    return steps


def _write_summary(pages: _Copy, distance: float) -> None:
    invoice = pages.invoice
    height = 85 + 11 * len(invoice.groups)
    if pages.top + distance + height > END:
        pages.start(has_items=False)
        distance = 11.05
    pages.top += distance
    pages.write_row(SUMMARY, invoice.summary)
    for number, group in enumerate(invoice.groups):
        pages.top += 10.9 if number else 12.6
        pages.write_row(SUMMARY, group)
    pages.top += 12.6 if invoice.groups else 14.25
    pages.write_row(SUMMARY, invoice.total)
    pages.top += 22.5
    pages.write_right(pages.top, 550.85, invoice.payable)
    pages.top += 12.3
    pages.write_right(pages.top, 548.85, invoice.words, WORDS)
    pages.top += 15.3
    pages.write(FOOT, pages.top, invoice.closing)


def _write_foot(pages: _Copy, page_number: str) -> None:
    invoice = pages.invoice
    below = FOOT_TOP + 15.1
    pages.write(FOOT, FOOT_TOP, invoice.number)
    pages.write_right(FOOT_TOP, 553.1, invoice.copies[pages.number])
    pages.write(FOOT, below, invoice.program)
    pages.write_middle(below, MIDDLE, page_number)
    pages.write_right(below, 552.6, invoice.program_note)
