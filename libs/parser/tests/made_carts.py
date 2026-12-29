"""Makes invoices with the layout ThriveCart, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 60.3
RIGHT = 534.5
MIDDLE = (LEFT + RIGHT) / 2
USUAL = 9.6
SMALL = 7.8
NOTE = 6.6
TOTAL = 8.4
LARGE = 16.8
LINE = 12
# The top of a text is this part of its size above its baseline.
ASCENT = 0.793
# At the start of the description of a row that is the first one of a page.
PAGE_BREAK = "\f"
LABEL_END = LEFT + 405.1


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeRow:
    """An item, or a payment that is due later."""

    names: Lines
    amount: str
    notes: Lines = ()
    is_later: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeCart:
    """What an invoice shows."""

    page_number: str = "Page {number} of {count}"
    date: str = "May 3rd 2031"
    company: str = "Company info"
    seller: Lines = ("Maple Test Lessons", "8 Invented Lane", "Placeholder Town")
    number: Lines = ("Invoice 000070001",)
    billing: str = "Billing info"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere", "Testland", "+000000000031")
    headline: str = "Total (USD)"
    amount: str = "$99.00"
    paid: Lines = ("Paid via credit card",)
    headers: Lines = ("Description", "Total")
    rows: tuple[MadeRow, ...] = (
        MadeRow(names=("Clay Course",), amount="$80.00", notes=("Paid at once ($75.00)",)),
        MadeRow(names=("Clay Evenings",), amount="$10.00"),
        MadeRow(names=("Monthly payments, starting Tue 3rd Jun '31",), amount="$35.00", is_later=True),
    )
    # The labels and the amounts.
    totals: tuple[tuple[str, str], ...] = (
        ("Subtotal:", "$90.00"),
        ("Sales tax (10%):", "$9.00"),
        ("Total:", "$99.00"),
    )
    support: Lines = ("Contact support: help@maple.example",)
    link: str = "Click here to manage your billing details and view purchase history"
    notice: str = "Your order was processed by ThriveCart. Copyright \N{COPYRIGHT SIGN} 2031+ All rights reserved."
    # The top of the totals and of the closing part, if they start a new page.
    totals_top: float | None = None
    closing_top: float | None = None
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far. Places are the tops of the texts."""

    def __init__(self) -> None:
        self.drawings = [b""]

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        self.drawings[-1] += draw_top(left, top, text, size)

    def write_right(self, top: float, text: str, size: float = USUAL, right: float = RIGHT) -> None:
        """Writes a line that ends at an edge."""
        self.write(right - measure(text, size), top, text, size)

    def write_center(self, top: float, text: str, size: float) -> None:
        left = MIDDLE - measure(text, size) / 2
        self.write(left, top, text, size)


def draw_top(left: float, top: float, text: str, size: float) -> bytes:
    """Draws a text by the place of its top."""
    return draw_text(left, top + ASCENT * size, text, size)


def make_cart(cart: MadeCart) -> bytes:
    """Draws an invoice."""
    pages = _Pages()
    place = _write_top(pages, cart)
    place = _write_rows(pages, cart, place)
    place = _write_totals(pages, cart, place)
    _write_closing(pages, cart, place)
    count = len(pages.drawings)
    drawings = []
    for number, drawing in enumerate(pages.drawings, start=1):
        wording = cart.page_number.format(number=number, count=count)
        drawings.append(drawing + _draw_page_number(wording))
    drawings[0] += _draw_extra(cart.extra)
    drawings[-1] += _draw_extra(cart.late_extra)
    return make_pdf(*drawings)


def _draw_extra(extra: tuple[ExtraText, ...]) -> bytes:
    return b"".join(draw_top(*text) for text in extra)


def _draw_page_number(text: str) -> bytes:
    size = 8
    left = MIDDLE - measure(text, size) / 2
    return draw_top(left, 815.2, text, size)


def _write_top(pages: _Pages, cart: MadeCart) -> float:
    """Returns the top of the header of the table."""
    if cart.date:
        pages.write_right(30.8, cart.date, SMALL, RIGHT - 3)
    first = 45.2
    if cart.company:
        pages.write_right(48.8, cart.company)
        last = _write_right_lines(pages, 64.5, cart.seller, USUAL, LINE)
        first = last + 24
    end = _write_number(pages, cart, first)
    if cart.billing and not cart.company:
        end = max(end, _write_buyer(pages, cart, first + 3.7, 15.7))
    headline = end + 34.6
    pages.write_right(headline, cart.headline)
    pages.write_right(headline + 13.2, cart.amount, LARGE)
    table = headline + 13.2 + 59.5
    if cart.paid:
        last = _write_right_lines(pages, headline + 34.4, cart.paid, SMALL, 9.75)
        table = last + 54.3
    if cart.billing and cart.company:
        table = max(table, _write_buyer(pages, cart, headline, 15.1) + 52.4)
    return table


def _write_right_lines(pages: _Pages, top: float, lines: Lines, size: float, distance: float) -> float:
    """Returns the top of the last line."""
    for index, line in enumerate(lines):
        pages.write_right(top + index * distance, line, size)
    return top + distance * (len(lines) - 1)


def _write_number(pages: _Pages, cart: MadeCart, top: float) -> float:
    if cart.number == ("Invoice",):
        pages.write_right(top, "Invoice", right=RIGHT - 3)
        return top
    return _write_right_lines(pages, top, cart.number, USUAL, LINE)


def _write_buyer(pages: _Pages, cart: MadeCart, top: float, distance: float) -> float:
    """Returns the top of the last line."""
    pages.write(LEFT, top, cart.billing)
    last = top
    for index, line in enumerate(cart.buyer):
        last = top + distance + index * LINE
        pages.write(LEFT, last, line)
    return last


def _write_headers(pages: _Pages, cart: MadeCart, top: float) -> None:
    description, total = cart.headers
    pages.write(LEFT + 3, top, description)
    pages.write_right(top, total, right=RIGHT - 3)


def _write_rows(pages: _Pages, cart: MadeCart, top: float) -> float:
    """Returns the top of the totals."""
    _write_headers(pages, cart, top)
    place = top + 26.3
    if not cart.rows:
        return top + 27.9
    has_notes = False
    for row in cart.rows:
        name, *others = row.names
        if name.startswith(PAGE_BREAK):
            pages.drawings.append(b"")
            _write_headers(pages, cart, 39.2)
            place = 66.2
        elif row.is_later:
            place -= 0.7
        names = (name.removeprefix(PAGE_BREAK), *others)
        place = _write_row(pages, row, names, place)
        has_notes = bool(row.notes)
    return place + 1 if has_notes else place + 1.5


def _write_row(pages: _Pages, row: MadeRow, names: Lines, top: float) -> float:
    """Returns the top of the next row."""
    left = LEFT + 12 if row.is_later else LEFT + 3
    pages.write_right(top, row.amount, right=RIGHT - 3)
    last = top
    for index, name in enumerate(names):
        last = top + index * LINE
        pages.write(left, last, name)
    if not row.notes:
        return last + 27
    place = last + 13.3
    for note in row.notes:
        pages.write(left, place, note, NOTE)
        place += LINE
    return place - LINE + 26


def _write_totals(pages: _Pages, cart: MadeCart, top: float) -> float:
    """Returns the top of the last row."""
    if cart.totals_top is not None:
        pages.drawings.append(b"")
        top = cart.totals_top
    place = top
    for index, (label, amount) in enumerate(cart.totals):
        place = top + index * 23.3
        pages.write_right(place, amount, TOTAL, RIGHT - 3)
        before_amount = RIGHT - 3 - measure(amount, TOTAL) - 3.3
        pages.write_right(place, label, TOTAL, min(LABEL_END, before_amount))
    return place


def _write_closing(pages: _Pages, cart: MadeCart, last_total: float) -> None:
    place = last_total + 36.7
    if len(pages.drawings) == 1:
        place = max(place, 584.6)
    if cart.closing_top is not None:
        pages.drawings.append(b"")
        place = cart.closing_top
    for line in cart.support:
        pages.write_center(place, line, TOTAL)
        place += 10.5
    if cart.support:
        place += 6
    pages.write_center(place, cart.link, NOTE)
    pages.write_center(place + 28, cart.notice, NOTE)
