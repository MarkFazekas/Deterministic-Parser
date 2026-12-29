"""Makes invoices with the layout Rounded Table, so that a test can change one thing in them."""

from dataclasses import dataclass, field

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 37.5
SHIP_LEFT = 218.3
DETAILS_RIGHT = 555.2
TABLE_LEFT = 48
TABLE_RIGHT = 547.4
FOOTER_LEFT = 39.8
FOOTER_MIDDLE = 305.75
FOOTER_RIGHT = 555.8
USUAL = 9.375
HEADER = 11.25
HEADING = 13.5
TITLE = 37.5
LINE = 15.25
HEADING_LINE = 25
DETAILS_ABOVE = 3
ROW_LINE = 13.65
FOOTER_LINE = 13.35
FIRST_LINE = 151.6
# The top of a text is this part of its size above its baseline.
ASCENT = 0.793
# As the first letter of a name: the row is the first one of a page.
PAGE_BREAK = "\f"


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeItem:
    """A row, each part of which can have several lines."""

    name: str = "Test Lantern"
    quantity: str = "1"
    price: str = "€10.00"
    tax: str = "€2.00"
    total: str = "€12.00"


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRoundedTable:
    """What an invoice shows."""

    title: str = "Invoice"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "00031 Nowhere", "Testland")
    heading: str = "Ship to"
    ship_to: Lines = ("Kim Placeholder", "8 Invented Lane")
    details: Lines = (
        "Order number: M-7001",
        "Invoice number: T-7002",
        "Invoice date: June 3 2031",
        "Order date: June 2 2031",
        "Payment Method: gift card",
        "Shipping method: by bicycle",
    )
    headers: Lines = ("Product", "Qty", "Price", "VAT", "Total")
    # The left edges of the columns, but the right edge of the last one.
    edges: tuple[float, ...] = (TABLE_LEFT, 364.6, 400.4, 452.9, TABLE_RIGHT)
    items: tuple[MadeItem, ...] = (
        MadeItem(name="Test Lantern", quantity="2", price="€600.00", tax="€240.00", total="€1.440.00"),
        MadeItem(name="Sending the parcel"),
    )
    totals: tuple[tuple[str, str], ...] = (
        ("Total excl. VAT", "€1.210.00"),
        ("VAT 20%", "€242.00"),
        ("Total incl. VAT", "€1.452.00"),
    )
    seller: Lines = ("Maple Test Pottery", "8 Clay Street", "00008 Placeholder Town")
    contact: Lines = ("www.maple.example", "help@maple.example")
    numbers: Lines = ("Company no. 00000031", "Account: EX00 0000 0031")
    # Whether the totals start a new page without a row, and where the footer starts if not at its usual place.
    are_totals_alone: bool = False
    is_footer_on_new_page: bool = False
    # It starts lower if only the space above it moves to the new page.
    page_start: float = 57.1
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


@dataclass(slots=True)
class _Pages:
    """The drawings of the pages so far. Places are the tops of the texts."""

    drawings: list[bytes] = field(default_factory=lambda: [b""])

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        self.write_extra(-1, ((left, top, text, size),))

    def write_right(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        # The font data does not have the euro, which is as wide as a digit.
        width = measure(text.replace("€", "0"), size)
        self.write(right - width, top, text, size)

    def write_lines(self, left: float, top: float, lines: Lines, distance: float = LINE) -> None:
        for index, line in enumerate(lines):
            self.write(left, top + index * distance, line)

    def write_right_lines(self, right: float, top: float, lines: Lines, distance: float = LINE) -> None:
        for index, line in enumerate(lines):
            self.write_right(right, top + index * distance, line)

    def write_centered_lines(self, middle: float, top: float, lines: Lines, distance: float) -> None:
        for index, line in enumerate(lines):
            left = middle - measure(line, USUAL) / 2
            self.write(left, top + index * distance, line)

    def write_extra(self, page: int, extra: tuple[ExtraText, ...]) -> None:
        """Writes texts at any place of a page."""
        for left, top, text, size in extra:
            baseline = top + ASCENT * size
            self.drawings[page] += draw_text(left, baseline, text, size)


def make_rounded_table(invoice: MadeRoundedTable) -> bytes:
    """Draws an invoice."""
    pages = _Pages()
    pages.write(LEFT, 78.6, invoice.title, TITLE)
    table = _write_columns(pages, invoice)
    place = _write_items(pages, invoice, table)
    last = _write_totals(pages, invoice, place)
    _write_footer(pages, invoice, last)
    pages.write_extra(0, invoice.extra)
    pages.write_extra(-1, invoice.late_extra)
    return make_pdf(*pages.drawings)


def _write_columns(pages: _Pages, invoice: MadeRoundedTable) -> float:
    """Writes the three columns above the table around the same middle, and returns the top of the table."""
    buyer = _measure_height(invoice.buyer)
    ship_to = _measure_height(invoice.ship_to)
    details = _measure_height(invoice.details)
    if invoice.ship_to:
        ship_to += HEADING_LINE
    highest = max(buyer, ship_to, details + 2 * DETAILS_ABOVE)
    middle = FIRST_LINE + highest / 2
    pages.write_lines(LEFT, middle - buyer / 2, invoice.buyer)
    if invoice.ship_to:
        top = middle - ship_to / 2
        pages.write(SHIP_LEFT, top, invoice.heading, HEADING)
        pages.write_lines(SHIP_LEFT, top + HEADING_LINE, invoice.ship_to)
    top = middle - DETAILS_ABOVE - details / 2
    pages.write_right_lines(DETAILS_RIGHT, top, invoice.details)
    has_columns = invoice.buyer or invoice.ship_to or invoice.details
    return FIRST_LINE + highest + 51 if has_columns else 192.9


def _measure_height(lines: Lines) -> float:
    """Measures from the first line to the last one."""
    return LINE * max(len(lines) - 1, 0)


def _write_cells(pages: _Pages, invoice: MadeRoundedTable, top: float, cells: Lines, size: float) -> None:
    *lefts, right = invoice.edges
    *texts, total = cells
    for left, text in zip(lefts, texts, strict=True):
        for index, line in enumerate(text.split("\n")):
            pages.write(left, top + index * ROW_LINE, line, size)
    for index, line in enumerate(total.split("\n")):
        pages.write_right(right, top + index * ROW_LINE, line, size)


def _write_items(pages: _Pages, invoice: MadeRoundedTable, table: float) -> float:
    """Returns the top of the totals."""
    _write_cells(pages, invoice, table, invoice.headers, HEADER)
    place = table + 28.4
    below = table + 29.2
    for item in invoice.items:
        if item.name.startswith(PAGE_BREAK):
            pages.drawings.append(b"")
            _write_cells(pages, invoice, 47.4, invoice.headers, HEADER)
            place = 75.8
        name = item.name.removeprefix(PAGE_BREAK)
        cells = (name, item.quantity, item.price, item.tax, item.total)
        _write_cells(pages, invoice, place, cells, USUAL)
        breaks = [cell.count("\n") for cell in cells]
        height = ROW_LINE * max(breaks)
        below = place + max(66.7, height + 27)
        place += height + 26.4
    return below


def _write_totals(pages: _Pages, invoice: MadeRoundedTable, place: float) -> float:
    """Returns the top of the last row."""
    if invoice.are_totals_alone:
        pages.drawings.append(b"")
        _write_cells(pages, invoice, 47.4, invoice.headers, HEADER)
        place = 76.6
    indents = (7.5, 7.5, 6)
    lower = (1.6, 0, 1.6)
    top = place
    for index, (label, amount) in enumerate(invoice.totals):
        kind = min(index, 2)
        top = place + 24.4 * index
        left = invoice.edges[1] + indents[kind]
        pages.write(left, top, label)
        pages.write_right(552, top + lower[kind], amount)
    return top


def _write_footer(pages: _Pages, invoice: MadeRoundedTable, last: float) -> None:
    top = last + 59.2
    if len(pages.drawings) == 1:
        # Up to four lines start at the same place. More lines end at the same place, a little lower than the fourth.
        columns = (invoice.seller, invoice.contact, invoice.numbers)
        count = max(map(len, columns))
        long_height = 36.3 + (count - 1) * FOOTER_LINE
        height = 79.55 if count <= 4 else long_height
        top = max(top, PAGE_HEIGHT - height)
    if invoice.is_footer_on_new_page:
        pages.drawings.append(b"")
        top = invoice.page_start
    pages.write_lines(FOOTER_LEFT, top, invoice.seller, FOOTER_LINE)
    pages.write_centered_lines(FOOTER_MIDDLE, top, invoice.contact, FOOTER_LINE)
    pages.write_right_lines(FOOTER_RIGHT, top, invoice.numbers, FOOTER_LINE)
