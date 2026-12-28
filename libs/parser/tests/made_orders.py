"""Makes invoices with the layout Shift Network, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# A quantity, the lines of a description, a unit price and a total.
MadeItem = tuple[str, Lines, str, str]
# A date, the lines of a description and an amount.
MadePayment = tuple[str, Lines, str]
Payments = tuple[MadePayment, ...]
Totals = tuple[Lines, ...]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 36.75
BLOCK = 39
HEADING = 40.5
CLOSING = 34.5
DESCRIPTION = 87.09
PAYMENT = 181.64
PRICE = 447.65
END = 519.75
USUAL = 9
LARGE = 11.25
CLOSING_SIZE = 9.75
LINE = 10.5
# The first line of a page, as the start of a text.
PAGE_BREAK = "\f"
PAGE_TOP = 45.07
# From the baseline of a text to its top, as a part of the font size.
ASCENT = 0.793
# The middles of the columns of the box.
BOX = (385, 438.8, 489.9)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeOrder:
    """What an invoice shows. A page break stands before the first text of a row, a heading or a line."""

    title: str = "Invoice"
    box_labels: Lines = ("Date", "Invoice #", "Due Date")
    day: str = "May 6, 2031"
    number: Lines = ("70311",)
    due_day: str = "05/06/2031"
    seller: Lines = ("Maple Test Lessons", "8 Invented Lane", "Placeholder Town")
    buyer_label: str = "TO:"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere")
    header: Lines = ("Qty", "Description", "Unit Price", "Total")
    items: tuple[MadeItem, ...] = (
        ("2", ("POT-1 - $40.00 - Pottery lesson", "for two people"), "$40.00", "$80.00"),
        ("1", ("TEST-FIVE - -$5.00",), "-$5.00", "-$5.00"),
    )
    total: Lines = ("Total Purchases", "$75.00")
    payments_heading: str = "Payments Made"
    payments: Payments = (("5/6/2031", ("Card - Approved",), "$50.00"),)
    total_payments: Lines = ("Total Payments & Adjustments", "$50.00")
    dues_heading: str = "Payments Due"
    dues: Payments = (("6/7/2031", ("Current",), "$25.00"),)
    balances: Totals = (("Outstanding Balance", "$25.00"), ("Balance Due Now", "$25.00"))
    # Lines below the tables: how far from the one above, and what is printed.
    closing: tuple[tuple[float, str], ...] = (
        (43.66, "Access to Your Purchase: https://maple.example.com/in"),
        (21, "Explore additional online programs and featured offerings here: https://maple.example.com/all"),
        (21, "Customer Support Email: ask@maple.example.com"),
        (21, "Customer Support Phone: +00 0000 0000"),
    )
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top of the last line."""

    def __init__(self) -> None:
        self.drawings = [b""]
        self.top: float = 0
        # What is repeated at the top of a new page, and the space below it.
        self.heading: tuple[Lines, float] = ((), 0)

    def write(self, left: float, text: str, size: float = USUAL) -> None:
        baseline = self.top + ASCENT * size
        printed = text.removeprefix(PAGE_BREAK)
        self.drawings[-1] += draw_text(left, baseline, printed, size)

    def write_up_to(self, right: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), text, size)

    def write_around(self, middle: float, text: str) -> None:
        self.write(middle - measure(text, USUAL) / 2, text)

    def write_block(self, lines: Lines) -> None:
        for line in lines:
            self.write(BLOCK, line)
            self.top += LINE

    def go_on(self, text: str, distance: float) -> None:
        """Goes down, or to the next page if the text starts with a page break."""
        if text.startswith(PAGE_BREAK):
            self.drawings.append(b"")
            self.top = PAGE_TOP
        else:
            self.top += distance

    def start_row(self, text: str) -> None:
        """Goes to the next row, which is below a repeated heading if the row starts a new page."""
        self.go_on(text, LINE)
        if text.startswith(PAGE_BREAK):
            self.write_heading(*self.heading)
            self.top += LINE

    def write_heading(self, cells: Lines, distance: float) -> None:
        """Writes a heading, so that the next row stands this far below it."""
        self.heading = (cells, distance)
        if len(cells) == 1:
            self.write(HEADING, cells[0], LARGE)
        else:
            count, description, price, total = cells
            self.write(BLOCK, count, LARGE)
            self.write(194.4, description, LARGE)
            self.write_up_to(443.26, price, LARGE)
            self.write_up_to(519, total, LARGE)
        self.top += distance - LINE


def make_order(order: MadeOrder, page: bytes = b"") -> bytes:
    """Draws an invoice; `page` adds entries to each page."""
    pages = _Pages()
    _write_top(pages, order)
    _write_items(pages, order)
    _write_payments(pages, order.payments_heading, order.payments, (order.total_payments,))
    _write_payments(pages, order.dues_heading, order.dues, order.balances)
    for distance, line in order.closing:
        pages.go_on(line, distance)
        pages.write(CLOSING, line, CLOSING_SIZE)
    for extra in order.extra:
        pages.drawings[0] += _draw_extra(extra)
    for late_extra in order.late_extra:
        pages.drawings[-1] += _draw_extra(late_extra)
    return make_pdf(*pages.drawings, page=page)


def _draw_extra(extra: ExtraText) -> bytes:
    left, top, text, size = extra
    return draw_text(left, top + ASCENT * size, text, size)


def _write_top(pages: _Pages, order: MadeOrder) -> None:
    pages.top = 43.47
    pages.write_up_to(517.5, order.title, 18)
    pages.top = 69.36
    for middle, label in zip(BOX, order.box_labels, strict=True):
        pages.write_around(middle, label)
    count = len(order.number)
    first_top = 88.86 if count == 1 else 85.11
    pages.top = first_top + (count - 1) * LINE / 2
    pages.write_around(BOX[0], order.day)
    pages.write_around(BOX[2], order.due_day)
    pages.top = first_top
    for line in order.number:
        pages.write_around(BOX[1], line)
        pages.top += LINE
    pages.top = 163.86
    pages.write_block(order.seller)
    pages.top += 18
    pages.write(LEFT, order.buyer_label)
    pages.top += 12.75 if order.buyer else LINE
    pages.write_block(order.buyer)
    pages.top += 22.21


def _write_items(pages: _Pages, order: MadeOrder) -> None:
    pages.write_heading(order.header, 16.08)
    for count, description, price, total in order.items:
        pages.start_row(count)
        pages.write(BLOCK, count)
        pages.write_up_to(PRICE, price)
        pages.write_up_to(END, total)
        _write_description(pages, DESCRIPTION, description)
    _write_total(pages, BLOCK, order.total)


def _write_payments(pages: _Pages, heading: str, payments: Payments, totals: Totals) -> None:
    pages.go_on(heading, 31.17)
    pages.write_heading((heading.removeprefix(PAGE_BREAK),), 17.58)
    for day, description, amount in payments:
        pages.start_row(day)
        pages.write(LEFT, day)
        pages.write_up_to(END, amount)
        _write_description(pages, PAYMENT, description)
    for total in totals:
        _write_total(pages, LEFT, total)


def _write_total(pages: _Pages, left: float, cells: Lines) -> None:
    label, amount = cells
    pages.start_row(label)
    pages.write(left, label)
    pages.write_up_to(END, amount)


def _write_description(pages: _Pages, left: float, lines: Lines) -> None:
    pages.write(left, lines[0])
    for line in lines[1:]:
        pages.start_row(line)
        pages.write(left, line)
