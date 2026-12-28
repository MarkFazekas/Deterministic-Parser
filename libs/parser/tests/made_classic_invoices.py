"""Makes invoices with the layout of Wise Classic, so that a test can change one thing in them."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf, move_down
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Iterable

Texts = tuple[str, ...]
# A new page starts at each `None`.
Lines = tuple[str | None, ...]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 70
MIDDLE = 252.7
UNIT_COST_RIGHT = 422
QUANTITY_RIGHT = 493
RIGHT = 542
LABEL_RIGHT = 488
# From the top of a text to its baseline, as a part of its size.
ASCENT = 0.793
LINE = 13.2
SMALL_LINE = 11.7
ROW = 17.5
PAGE_TOP = 58
# The lowest baseline of a page, from its end.
LAST_BASELINE = 60
USUAL_BUYER_TOP = 167
USUAL_HEADER_TOP = 290.6


@dataclass(frozen=True, slots=True, kw_only=True)
class ClassicInvoice:
    """What an invoice shows. In the texts of an item, a line break starts a new line and a form feed a new page."""

    name: Texts = ("Sample Seller LLC",)
    address: Lines = ("1 Example Street", "Sample City")
    contacts: Texts = ("555-0100", "seller@invoice.example")
    # The first text of each block is its label.
    buyer: Lines = ("BILLED TO", "Sample Buyer Inc.", "2 Example Street")
    title: str = "Invoice"
    number: Texts = ("INVOICE NUMBER", "A-17")
    day: Texts = ("DATE OF ISSUE", "12/27/2026")
    header: tuple[Texts, Texts] = (("", "UNIT", "QTY/HR", ""), ("DESCRIPTION", "COST", "RATE", "AMOUNT"))
    # A new page starts at each `None`.
    items: tuple[Texts | None, ...] = (
        ("Garden chair\nwith a red cover", "$40.00", "2", "$80.00"),
        ("Cushion", "$12.50", "1", "$12.50"),
    )
    rows: tuple[tuple[str, str], ...] = (
        ("SUBTOTAL", "$92.50"),
        ("DISCOUNT", "-$10.00"),
        ("(TAX RATE)", "10%"),
        ("TAX", "$8.25"),
    )
    total: Texts = ("INVOICE TOTAL", "$90.75")
    terms: Lines = ("TERMS", "Payment is due within 15 days.")
    bank: Lines = ("BANK ACCOUNT DETAILS", "Account holder: Sample Holder", "Account number: 000")
    banner: str = ""
    # Text at any place of the first page.
    extra: tuple[ExtraText, ...] = ()
    # Text at any place of the last page.
    extra_at_the_end: tuple[ExtraText, ...] = ()
    # The size of the print, as in the dialog of a browser.
    scale: float = 1
    # Text that a browser adds to every page, with `{number}` and `{count}` for the page number. It is never scaled.
    added: tuple[ExtraText, ...] = ()
    # The left edge of the table, which long numbers move into the column beside it.
    table_left: float = MIDDLE
    # The space that is left at the end of the first page where a text goes on at the second one, in points.
    room: float = 0


@dataclass(slots=True)
class _Pages:
    """The drawings of the pages so far."""

    # The last baseline of a full page before it is scaled.
    end: float
    drawings: list[bytes] = field(default_factory=lambda: [b""])

    def break_text(self, last_top: float, size: float = 10) -> None:
        """Starts a page. The last line above it is at the end of its page, if that is the first one."""
        if len(self.drawings) == 1:
            last_baseline = last_top + ASCENT * size
            distance = self.end - last_baseline
            self.drawings[0] = move_down(self.drawings[0], distance)
        self.drawings.append(b"")

    def write(self, left: float, top: float, text: str, size: float = 10) -> None:
        baseline = top + ASCENT * size
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, top: float, text: str, size: float = 10) -> None:
        widths = FONT_METRICS["Helvetica"][1]
        width = sum(widths[letter] for letter in text) * size
        self.write(right - width / 1000, top, text, size)

    def write_lines(
        self,
        top: float,
        lines: Iterable[str | None],
        distance: float,
        size: float = 10,
        left: float = LEFT,
    ) -> float:
        """Writes lines and returns the top of the next one."""
        for line in lines:
            if line is None:
                self.break_text(top - distance, size)
                top = PAGE_TOP
            else:
                self.write(left, top, line, size)
                top += distance
        return top


def make_classic_invoice(invoice: ClassicInvoice) -> bytes:
    """Draws an invoice."""
    pages = _Pages(_find_end(invoice))
    for extra in invoice.extra:
        pages.write(*extra)
    top = _write_parties(pages, invoice)
    _write_details(pages, invoice, top)
    top = _write_items(pages, invoice, top)
    _write_closing(pages, invoice, top + 14)
    for extra in invoice.extra_at_the_end:
        pages.write(*extra)
    drawings: list[bytes] = []
    count = len(pages.drawings)
    scale = invoice.scale
    for drawing in pages.drawings:
        banner = draw_text(373.6, 767.3, invoice.banner, 8) if invoice.banner else b""
        # A page is scaled towards its top left corner.
        start = b"q %g 0 0 %g 0 %g cm " % (scale, scale, PAGE_HEIGHT * (1 - scale))
        added = _draw_added(invoice, len(drawings) + 1, count)
        drawings.append(b"".join((start, drawing, banner, b"Q ", added)))
    return make_pdf(*drawings)


def _find_end(invoice: ClassicInvoice) -> float:
    """Returns the last baseline of the first page, before it is scaled."""
    on_paper = PAGE_HEIGHT - LAST_BASELINE - invoice.room
    return on_paper / invoice.scale


def _draw_added(invoice: ClassicInvoice, number: int, count: int) -> bytes:
    drawn = []
    for left, baseline, text, size in invoice.added:
        numbered = text.format(number=number, count=count)
        drawn.append(draw_text(left, baseline, numbered, size))
    return b"".join(drawn)


def _write_parties(pages: _Pages, invoice: ClassicInvoice) -> float:
    """Writes the seller and the buyer, and returns the top of the table."""
    below_name = pages.write_lines(62, invoice.name, 33.6, 24)
    if invoice.name:
        below_name -= 1.6
    else:
        below_name = 94
    below_contacts = pages.write_lines(below_name, invoice.contacts, 16.5, left=MIDDLE)
    below = max(pages.write_lines(below_name, invoice.address, 16.5), below_contacts)
    top = max(USUAL_BUYER_TOP, below + 7)
    if not invoice.buyer:
        return USUAL_HEADER_TOP
    label, *buyer = invoice.buyer
    pages.write(LEFT, top, label or "", 9)
    below = pages.write_lines(top + 15.5, buyer, 16.5)
    is_moved = None in buyer
    return below + 10 if is_moved else max(USUAL_HEADER_TOP, below + 10)


def _write_details(pages: _Pages, invoice: ClassicInvoice, top: float) -> None:
    """Writes the title with the number and the date, which stand beside the table."""
    pages.write(LEFT, top + 20.7, invoice.title, 18)
    top += 56.3
    if invoice.number:
        label, *number = invoice.number
        pages.write(LEFT, top, label, 9)
        below = pages.write_lines(top + 18, number, LINE)
        top = max(top + 54, below + 22.5)
    if invoice.day:
        label, *day = invoice.day
        pages.write(LEFT, top, label, 9)
        pages.write_lines(top + 18, day, LINE)


def _write_items(pages: _Pages, invoice: ClassicInvoice, top: float) -> float:
    """Writes the table and returns the end of its last item."""
    _write_header(pages, invoice, top)
    top += 45
    for item in invoice.items:
        if item is None:
            pages.drawings.append(b"")
            _write_header(pages, invoice, 59.6)
            top = 104
            continue
        if "\f" in item[0]:
            top = _write_broken_item(pages, invoice, top + 5, item)
            continue
        top = _write_item(pages, invoice, top, item)
    return max(top, 450)


def _write_item(pages: _Pages, invoice: ClassicInvoice, top: float, item: Texts) -> float:
    """Writes an item, whose texts all have the same middle, and returns the top of the next one."""
    cells = [text.split("\n") for text in item]
    line_count = max(map(len, cells))
    height = max(line_count * LINE + 5, 28)
    for column, lines in enumerate(cells):
        start = top + (height - len(lines) * LINE) / 2
        for number, line in enumerate(lines):
            _write_cell(pages, invoice, column, start + number * LINE, line)
    return top + height


def _write_broken_item(pages: _Pages, invoice: ClassicInvoice, top: float, item: Texts) -> float:
    """Writes an item that is taller than its page, whose numbers are beside its first line."""
    description, *numbers = item
    for column, text in enumerate(numbers, start=1):
        _write_cell(pages, invoice, column, top, text)
    first, *others = description.split("\f")
    left = invoice.table_left
    top = pages.write_lines(top, first.split("\n"), LINE, left=left)
    for part in others:
        pages.break_text(top - LINE)
        _write_header(pages, invoice, 59.6)
        top = pages.write_lines(108, part.split("\n"), LINE, left=left)
    return top + 5


def _write_header(pages: _Pages, invoice: ClassicInvoice, top: float) -> None:
    for number, line in enumerate(invoice.header):
        for column, text in enumerate(line):
            _write_cell(pages, invoice, column, top + 12.8 * number, text)


def _write_cell(pages: _Pages, invoice: ClassicInvoice, column: int, top: float, text: str) -> None:
    if column == 0:
        pages.write(invoice.table_left, top, text)
    else:
        rights = (UNIT_COST_RIGHT, QUANTITY_RIGHT, RIGHT)
        pages.write_up_to(rights[column - 1], top, text)


def _write_closing(pages: _Pages, invoice: ClassicInvoice, top: float) -> None:
    end = top
    for label, amount in invoice.rows:
        pages.write_up_to(LABEL_RIGHT, end, label, 9)
        pages.write_up_to(RIGHT, end, amount)
        end += ROW
    _write_total(pages, invoice.total, end + 11.7)
    top = _write_block(pages, top + ROW, invoice.terms, 21.7, 10)
    _write_block(pages, top, invoice.bank, 27.8, 9)


def _write_total(pages: _Pages, total: Texts, top: float) -> None:
    for label in total[:1]:
        pages.write_up_to(RIGHT, top, label, 9)
    for amount in total[1:]:
        pages.write_up_to(RIGHT, top + 36.2, amount, 24)
        top += 31.5


def _write_block(pages: _Pages, top: float, lines: Lines, distance: float, size: float) -> float:
    """Writes a label and the text below it, and returns the top of the next label."""
    if not lines:
        return top
    pages.write_lines(top, lines[:1], 0, 9)
    line = LINE if size == 10 else SMALL_LINE
    text = lines[1:]
    end = pages.write_lines(top + distance, text, line, size)
    return end + 3
