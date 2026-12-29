"""Makes pages with the layout Transaction Details, so that a test can change one thing in them."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from made_statements import measure

if TYPE_CHECKING:
    from collections.abc import Sequence

Lines = tuple[str, ...]
# A label and the lines below it. The status of the transaction is larger than the others.
MadeField = tuple[str, Lines]
# The lines of the date, the type and the details, and the three amounts.
MadeActivity = tuple[str, Lines, Lines, Lines]
# The lines of the item ID and of the name, the quantity, the price and the subtotal.
MadeItem = tuple[Lines, Lines, str, str, str]
MadeRow = tuple[str, str]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 48.5
RIGHT = 553.5
HELP_LEFT = 57
FIELD_COLUMNS = (48.5, 177.75, 307, 436.25)
ORDER_COLUMNS = (48.5, 124.25, 326.25, 402)
ACTIVITY_COLUMNS = (48.5, 117.5, 289.5)
ACTIVITY_ENDS = (407.5, 474, RIGHT)
SMALL = 7
USUAL = 9
HEADING = 12
TITLE = 14
# The top of a text is this part of its size above its baseline.
ASCENT = 0.718
PAGE_BREAK = "\f"
PAGE_TOP = 31.5
# From the top of a line of a small text to that of the next one.
SMALL_LINE = 12
ORDER_HEADER = ("Item ID", "Item name", "Quantity", "Price", "Subtotal")
ACTIVITY_HEADER = ("Date", "Type", "Details", "Gross amount", "Fee amount", "Net amount")
STATUS = "Transaction status"
STATUS_INDENT = 1.5
# From the top of the last line of a row or a text to that of the next part.
TO_NEXT_ROW = 28
ABOVE_HEADING = 17.4
BELOW_HEADING = 22.6
BELOW_STATUS = 23.8
# From a heading to the header of its table.
TO_HEADER = 22.4


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeTransaction:
    """What a page shows. A page break is the start of a heading, of a row or of a line of a text."""

    page_title: str = "Transaction details"
    title: str = "Payment sent to Maple Test Goods"
    # The first three stand beside the gross amount, and the others below.
    fields: tuple[MadeField, ...] = (
        ("Date", ("04 October 2031 at 3:07:08 PM CET",)),
        ("Transaction type", ("Checkout",)),
        ("Transaction ID", ("TEST0TRANSACTION1",)),
        (STATUS, ("Completed",)),
        ("Invoice ID", ("T-501",)),
    )
    gross_label: str = "Gross amount"
    gross: str = "-$55,10 USD"
    address_heading: str = "Billing address"
    address: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere", "Confirmed")
    tracking: Lines = ("Add the number of a parcel to follow it.",)
    # From the heading to the hint about tracking, in the later design.
    to_hint: float = BELOW_HEADING
    activity_header: Lines = ACTIVITY_HEADER
    activities: tuple[MadeActivity, ...] = ()
    order_heading: str = "Order details"
    order_header: Lines = ORDER_HEADER
    items: tuple[MadeItem, ...] = (
        (("Item # 7001",), ("Pottery tile",), "2", "$21,30 USD", "$42,60 USD"),
        (("-",), ("Brush",), "1", "$6,45 USD", "$6,45 USD"),
    )
    order_total: MadeRow = ("Purchase Total", "$49,05 USD")
    rows_heading: str = "Amount details"
    rows: tuple[MadeRow, ...] = (
        ("Purchase Total", "-$49,05 USD"),
        ("Sales Tax", "-$3,10 USD"),
        ("Shipping Amount", "-$5,20 USD"),
        ("Handling Amount", "$0,00 USD"),
        ("Insurance Amount", "$0,00 USD"),
        ("Discount", "$2,25 USD"),
        ("Gross Amount", "-$55,10 USD"),
        ("Sample Pay Transaction Fee", "$0,00 USD"),
        ("Net Amount", "-$55,10 USD"),
    )
    link: str = ""
    # The label and the lines below it.
    card: Lines = ()
    contact_label: str = "Contact information"
    receiver: Lines = ("Maple Test Goods", "https://maple.example", "hello@maple.example")
    receiver_status: str = "The receiver of this payment is Verified"
    help_text: str = "Need help? Ask Sample Pay about this payment."
    # From the line above the box with the help.
    to_help: float = 21
    memo_heading: str = "Memo"
    memo: Lines = ()
    # How large the browser prints the page.
    scale: float = 1
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class Pages:
    """The drawings of the pages so far, and the top of the last line."""

    def __init__(self) -> None:
        """Starts at the top of the first page."""
        self.drawings = [b""]
        self.top: float = 0

    def write(self, left: float, text: str, size: float = USUAL) -> None:
        """Writes a text on the last line."""
        self.write_at(-1, (left, self.top, text, size))

    def write_at(self, page: int, extra: ExtraText) -> None:
        """Writes a text at any place of a page."""
        left, top, text, size = extra
        baseline = top + ASCENT * size
        self.drawings[page] += draw_text(left, baseline, text, size)

    def write_starts(self, lefts: Sequence[float], texts: Lines) -> None:
        """Writes texts on the last line that start at some edges."""
        for left, text in zip(lefts, texts, strict=True):
            self.write(left, text)

    def write_ends(self, rights: Sequence[float], texts: Lines) -> None:
        """Writes texts on the last line that end at some edges."""
        for right, text in zip(rights, texts, strict=True):
            self.write(right - measure(text, USUAL), text)

    def go_on(self, text: str, distance: float) -> str:
        """Goes down, or to the next page if the text starts with a page break, and returns the text without it."""
        if text.startswith(PAGE_BREAK):
            self.drawings.append(b"")
            self.top = PAGE_TOP
        else:
            self.top += distance
        return text.removeprefix(PAGE_BREAK)

    def write_heading(self, text: str, distance: float, *, left: float = LEFT, size: float = HEADING) -> None:
        """Writes a heading below the last line."""
        self.write(left, self.go_on(text, distance), size)

    def write_block(self, lines: Lines, first: float, *, left: float = LEFT, size: float = SMALL) -> None:
        """Writes the lines of a small text."""
        distance = first
        for line in lines:
            self.write(left, self.go_on(line, distance), size)
            distance = SMALL_LINE

    def write_cell(self, left: float, lines: Lines) -> None:
        """Writes the lines of a cell around the middle of its row."""
        middle = self.top
        self.top -= 4 * (len(lines) - 1)
        for line in lines:
            self.write(left, line)
            self.top += 8
        self.top = middle


def make_transaction(made: MadeTransaction) -> bytes:
    """Draws a page."""
    pages = Pages()
    space = _write_top(pages, made)
    texts = (
        (made.address_heading, made.address, BELOW_HEADING),
        ("Tracking Information", made.tracking, made.to_hint),
    )
    for heading, lines, distance in texts:
        if lines:
            pages.write_heading(heading, space)
            pages.write_block(lines, distance)
            space = ABOVE_HEADING
    _write_tables(pages, made, space)
    _write_below(pages, made)
    for extra in made.extra:
        pages.write_at(0, extra)
    for late in made.late_extra:
        pages.write_at(-1, late)
    # The top left corner of the page stays where it is.
    top = PAGE_HEIGHT * (1 - made.scale)
    matrix = b"%g 0 0 %g 0 %g cm " % (made.scale, made.scale, top)
    return make_pdf(*(matrix + drawing for drawing in pages.drawings))


def _write_top(pages: Pages, made: MadeTransaction) -> float:
    """Returns the distance to the first heading."""
    pages.top = 42.4
    pages.write(LEFT, made.page_title)
    pages.top = 66
    if made.title:
        pages.write(LEFT, made.title, TITLE)
    pages.top = 100.7
    gross_left = FIELD_COLUMNS[-1]
    pages.write(gross_left, made.gross_label, SMALL)
    # The gross amount is the lowest text of the first row, if no other field has two lines.
    lowest = 15.7
    gross_top = pages.top + lowest
    pages.write_at(0, (gross_left, gross_top, made.gross, HEADING))
    space = _write_fields(pages, made.fields[:3], lowest)
    if made.fields[3:]:
        pages.top += TO_NEXT_ROW
        space = _write_fields(pages, made.fields[3:7], 0)
    if made.fields[7:]:
        pages.top += TO_NEXT_ROW
        space = _write_fields(pages, made.fields[7:], 0)
    return space


def _write_fields(pages: Pages, row: tuple[MadeField, ...], lowest: float) -> float:
    """Writes a row, goes to its lowest line, and returns the distance from there to a heading."""
    start = pages.top
    for left, (label, lines) in zip(FIELD_COLUMNS, row, strict=False):
        pages.top = start
        pages.write(left, label, SMALL)
        for line in lines:
            pages.top += 12
            if label == STATUS:
                pages.write(left + STATUS_INDENT, line)
            else:
                pages.write(left, line, SMALL)
        lowest = max(lowest, pages.top - start)
    pages.top = start + lowest
    has_status = STATUS in dict(row) and lowest == 12
    return BELOW_STATUS if has_status else ABOVE_HEADING


def _write_tables(pages: Pages, made: MadeTransaction, space: float) -> None:
    if made.activities:
        pages.write_heading("Transaction Activity", space)
        _write_activities(pages, made)
        space = 20.6
    if made.items:
        pages.write_heading(made.order_heading, space)
        _write_order(pages, made)
        space = 22.6
    pages.write_heading(made.rows_heading, space)
    pages.top += TO_HEADER
    pages.write(LEFT, "Item")
    pages.write_ends((RIGHT,), ("Subtotal",))
    distance = 17
    for label, amount in made.rows:
        pages.write(LEFT, pages.go_on(label, distance))
        pages.write_ends((RIGHT,), (amount,))
        distance = 16


def _write_activities(pages: Pages, made: MadeTransaction) -> None:
    pages.top += TO_HEADER
    pages.write_starts(ACTIVITY_COLUMNS, made.activity_header[:3])
    pages.write_ends(ACTIVITY_ENDS, made.activity_header[3:])
    pages.top += 17
    for day, kind, details, amounts in made.activities:
        cells = ((day,), kind, details)
        for left, lines in zip(ACTIVITY_COLUMNS, cells, strict=True):
            pages.write_cell(left, lines)
        pages.write_ends(ACTIVITY_ENDS, amounts)
        pages.top += 16
    pages.top -= 16


def _write_order(pages: Pages, made: MadeTransaction) -> None:
    pages.top += TO_HEADER
    _write_order_header(pages, made.order_header)
    label, total = made.order_total
    # The total is a row that has no other cells.
    rows = (*made.items, ((label,), (), "", "", total))
    height = 18
    for item_id, name, *numbers in rows:
        text = "\n".join(item_id)
        if text.startswith(PAGE_BREAK):
            pages.go_on(text, 0)
            _write_order_header(pages, made.order_header)
            height = 18
        own_height = 8 * max(len(item_id), len(name), 2)
        pages.top += (height + own_height) / 2
        height = own_height
        printed = tuple(text.removeprefix(PAGE_BREAK).split("\n"))
        _write_item(pages, printed, name, tuple(numbers))


def _write_item(pages: Pages, item_id: Lines, name: Lines, numbers: Lines) -> None:
    quantity, price, subtotal = numbers
    cells = (item_id, name, (quantity,), (price,))
    for left, lines in zip(ORDER_COLUMNS, cells, strict=True):
        pages.write_cell(left, lines)
    pages.write_ends((RIGHT,), (subtotal,))


def _write_order_header(pages: Pages, header: Lines) -> None:
    pages.write_starts(ORDER_COLUMNS, header[:-1])
    pages.write_ends((RIGHT,), header[-1:])


def _write_below(pages: Pages, made: MadeTransaction) -> None:
    space = 23.1
    if made.link:
        pages.write_block((made.link,), 33.6)
        space = 24.5
    if made.card:
        pages.write_block(made.card, 27.8)
        space = ABOVE_HEADING
    if made.receiver:
        pages.write_heading("Customer details", space)
        pages.write_block((made.contact_label, *made.receiver), BELOW_HEADING)
        space = ABOVE_HEADING
    if made.receiver_status:
        pages.write_block((made.receiver_status,), 10.3)
    if made.help_text:
        text = pages.go_on(made.help_text, made.to_help)
        pages.write(HELP_LEFT, text, SMALL)
        space = 25
    if made.memo:
        pages.write_heading(made.memo_heading, space)
        pages.write_block(made.memo, BELOW_HEADING)
