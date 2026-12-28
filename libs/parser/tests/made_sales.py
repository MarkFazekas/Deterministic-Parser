"""Makes invoices with the layout Digistore24, so that a test can change one thing in them."""

from dataclasses import dataclass
from operator import add

from made_pdfs import draw_text, make_pdf, move_down
from made_statements import measure

Lines = tuple[str, ...]
# A product number, the lines of a description, a unit price, a quantity and a total price.
MadeItem = tuple[str, Lines, str, str, str]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 45.4
RIGHT = 550
DESCRIPTION = 129.4
UNIT_PRICE = 381.7
QUANTITY = 465.8
SELLER = 428.3
MIDDLE = 297.7
USUAL = 8
SMALL = 6
PAGE_BREAK = "\f"
# The first baseline of a page, and the one below a repeated header.
TOP = 25.5
# The last baseline of a full page.
END = 725


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeSale:
    """What an invoice shows.

    A page break is a line of a description, or the start of a product number, a discount, a total or a note.
    """

    seller: Lines = ("Maple Test Lessons", "8 Invented Lane", "Placeholder Town")
    sender: str = "Maple Test Lessons \N{BULLET} 8 Invented Lane \N{BULLET} Placeholder Town"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere")
    title: str = "Tax Invoice"
    day: str = "05/23/2031"
    numbers: Lines = ("Invoice no: T-501", "Order no: ORD-9", "Customer no: CUS-3")
    header: Lines = ("Product", "Unit price", "Quantity", "Total price")
    items: tuple[MadeItem, ...] = (
        ("7001", ("Pottery lesson", "for two people"), "EUR 40.00", "2", "EUR 80.00"),
        ("7002", ("Clay",), "EUR 6.50", "3", "EUR 19.50"),
    )
    # A label, a rate and an amount.
    discount: Lines = ('Discount code "TEST-FIVE"', "-20%", "EUR -19.90")
    totals: tuple[tuple[str, str], ...] = (
        ("Net sum:", "EUR 79.60"),
        ("VAT Sample Land (10%):", "EUR 7.96"),
        ("Total sum:", "EUR 87.56"),
    )
    # The number of lines from the one above, and the text.
    notes: tuple[tuple[int, str], ...] = (
        (4, "Date of service performance: 05/24/2031"),
        (3, "You have agreed to the following payment conditions: Pay once"),
        (2, "Money is taken from a pretend account."),
        (3, "Nothing here is real."),
    )
    footer: Lines = ("Maple Test Lessons | 8 Invented Lane", "VAT ID Sample Land: QQ000")
    page_number: str = "Page {page}/{count}"
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()
    # The space that is left at the end of the first page, in points.
    room: float = 0


class _Pages:
    """The drawings of the pages so far, and the place of the last line."""

    def __init__(self, end: float = END) -> None:
        self.drawings = [b""]
        self._end = end
        self.baseline: float = 0

    def write(self, left: float, text: str, size: float = USUAL) -> None:
        self.drawings[-1] += draw_text(left, self.baseline, text, size)

    def write_up_to(self, right: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), text, size)

    def write_block(self, left: float, baseline: float, lines: Lines, size: float) -> None:
        self.baseline = baseline
        for line in lines:
            self.write(left, line, size)
            self.baseline += 1.25 * size

    def start_page(self) -> None:
        """Starts a page. The last line above it is at the end of its page, if that is the first one."""
        if len(self.drawings) == 1:
            distance = self._end - self.baseline
            self.drawings[0] = move_down(self.drawings[0], distance)
        self.drawings.append(b"")
        self.baseline = TOP


def make_sale(sale: MadeSale, page: bytes = b"") -> bytes:
    """Draws an invoice; `page` adds entries to each page."""
    pages = _Pages(END - sale.room)
    _write_top(pages, sale)
    _write_table(pages, sale)
    _write_totals(pages, sale)
    _write_notes(pages, sale)
    _write_extra(pages, 0, sale.extra)
    _write_extra(pages, -1, sale.late_extra)
    count = len(pages.drawings)
    numbers = range(1, count + 1)
    footers = [_draw_footer(sale, number, count) for number in numbers]
    drawings = map(add, pages.drawings, footers, strict=True)
    return make_pdf(*drawings, page=page)


def _draw_footer(sale: MadeSale, page: int, count: int) -> bytes:
    """Draws what is at the bottom of a page."""
    last = _Pages()
    last.baseline = 744
    for line in sale.footer:
        width = measure(line, SMALL)
        last.write(MIDDLE - width / 2, line, SMALL)
        last.baseline += 7.5
    last.baseline = 815
    number = sale.page_number.format(page=page, count=count)
    last.write_up_to(557.2, number, SMALL)
    return last.drawings[0]


def _write_top(pages: _Pages, sale: MadeSale) -> None:
    pages.write_block(SELLER, 27.5, sale.seller, 7)
    if sale.sender:
        pages.write_block(LEFT, 92, (sale.sender,), SMALL)
    pages.write_block(LEFT, 108.1, sale.buyer, USUAL)
    # The top of a text is a part of its size above its baseline, so the larger title starts higher.
    pages.baseline += 57.9 + (14 - USUAL) * 0.93
    pages.write(LEFT, sale.title, 14)
    pages.baseline += 26.3 - (14 - USUAL) * 0.93
    pages.write_up_to(RIGHT, sale.day)
    pages.write_block(LEFT, pages.baseline, sale.numbers, USUAL)
    pages.baseline += 10


def _write_table(pages: _Pages, sale: MadeSale) -> None:
    _write_row(pages, sale.header)
    for product, description, *numbers in sale.items:
        _start_row(pages, sale, product, 1)
        _write_row(pages, (product.removeprefix(PAGE_BREAK), *numbers))
        pages.write(DESCRIPTION, description[0])
        for line in description[1:]:
            _write_next_line(pages, sale, line)
    if sale.discount:
        label, rate, amount = sale.discount
        _start_row(pages, sale, label, 2)
        pages.write(DESCRIPTION, label.removeprefix(PAGE_BREAK))
        pages.write_up_to(QUANTITY, rate)
        pages.write_up_to(RIGHT, amount)


def _write_totals(pages: _Pages, sale: MadeSale) -> None:
    distance = 2
    for row_label, row_amount in sale.totals:
        _go_on(pages, row_label, distance)
        # On a new page, half of the space above the first row stays.
        if distance == 2 and row_label.startswith(PAGE_BREAK):
            pages.baseline += 10
        distance = 1
        pages.write_up_to(QUANTITY, row_label.removeprefix(PAGE_BREAK))
        pages.write_up_to(RIGHT, row_amount)


def _write_next_line(pages: _Pages, sale: MadeSale, line: str) -> None:
    """Writes a line of a description, or a page break with the repeated header."""
    if line == PAGE_BREAK:
        pages.start_page()
        _write_row(pages, sale.header)
    else:
        pages.baseline += 10
        pages.write(DESCRIPTION, line)


def _start_row(pages: _Pages, sale: MadeSale, text: str, line_count: int) -> None:
    """Goes to the line of the next row, which is below a repeated header if the row starts a new page."""
    if text.startswith(PAGE_BREAK):
        pages.start_page()
        _write_row(pages, sale.header)
    pages.baseline += 10 * line_count


def _write_row(pages: _Pages, cells: Lines) -> None:
    product, unit_price, quantity, total = cells
    pages.write(LEFT, product)
    pages.write_up_to(UNIT_PRICE, unit_price)
    pages.write_up_to(QUANTITY, quantity)
    pages.write_up_to(RIGHT, total)


def _go_on(pages: _Pages, text: str, line_count: int) -> None:
    """Goes some lines down, or to the next page if the text starts with a page break."""
    if text.startswith(PAGE_BREAK):
        pages.start_page()
    else:
        pages.baseline += 10 * line_count


def _write_notes(pages: _Pages, sale: MadeSale) -> None:
    for line_count, note in sale.notes:
        _go_on(pages, note, line_count)
        pages.write(LEFT, note.removeprefix(PAGE_BREAK))


def _write_extra(pages: _Pages, index: int, extra: tuple[ExtraText, ...]) -> None:
    for text in extra:
        pages.drawings[index] += draw_text(*text)
