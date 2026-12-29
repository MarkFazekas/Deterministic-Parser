"""Makes receipts with the layout Terms and Notes, so that a test can change one thing in them."""

from dataclasses import dataclass
from io import BytesIO

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from made_statements import measure
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

Lines = tuple[str, ...]
# The lines of the name, the price, the quantity and the subtotal.
MadeItem = tuple[Lines, str, str, str]
# The label and the amount.
MadeRow = tuple[str, str]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

PAPER = (624, 851)
LEFT = 6.75
RIGHT = 617.25
BESIDE = 164.5
TOTALS = 401.25
TABLE_LEFT = 7.5
TABLE_RIGHT = 616.5
PRICE_RIGHT = 407.1
QUANTITY_MIDDLE = 437.85
TITLE = 27
NAME = 15
LAST = 12
USUAL = 10.5
LINE = 15
# The top of a text is this part of its size above its baseline.
ASCENT = 0.793
# At the start of a text, it goes to the next page.
PAGE_BREAK = "\f"
PAGE_TOP = 39.12
OLD_SPACE = 30


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeReceipt:
    """What a receipt shows. A name, a label of the totals and a line of the terms can start with a page break."""

    title: str = "RECEIPT"
    seller_name: Lines = ("Maple Test Lessons",)
    seller_details: Lines = ("555 0100", "8 Invented Lane", "https://maple.example")
    buyer: Lines = ("Billed to", "Sam Placeholder", "sam@maple.example", "Nowhere")
    number: Lines = ("Receipt No", "T-501")
    day: Lines = ("Date Paid", "May 3, 2031")
    headers: Lines = ("ITEM NAME", "PRICE", "QTY", "SUBTOTAL")
    items: tuple[MadeItem, ...] = (
        (("Pottery lessons with", "a test wheel"), "$45.00", "2", "$90.00"),
        (("Clay",), "$7.50", "1", "$7.50"),
    )
    rows: tuple[MadeRow, ...] = (("Subtotal", "$97.50"), ("Discount", "-$18.25"), ("Total (USD)", "$79.25"))
    last: MadeRow = ("Amount Paid (USD)", "$79.25")
    terms: Lines = ("Terms & Notes", "Bring an apron.", "Lessons start at ten.")
    # The older form has more space above the totals, and its numbers are in the middle of the item.
    is_old: bool = False
    # Each of these can differ from the form, to mix the two.
    number_move: float | None = None
    totals_space: float | None = None
    totals_left: float = TOTALS
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()
    # How large everything is printed.
    scale: float = 1


class _Pages:
    """The drawings of the pages so far. Places are the tops of the texts."""

    def __init__(self) -> None:
        self.drawings = [b""]

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        baseline = top + ASCENT * size
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_right(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), top, text, size)

    def write_lines(self, left: float, top: float, lines: Lines) -> float:
        """Returns the top of the last line."""
        for index, line in enumerate(lines):
            self.write(left, top + index * LINE, line)
        return top + LINE * (len(lines) - 1)

    def start(self, text: str, top: float) -> tuple[str, float]:
        """Goes to the next page if the text starts with a page break, and returns the text and its place."""
        if not text.startswith(PAGE_BREAK):
            return text, top
        self.drawings.append(b"")
        return text.removeprefix(PAGE_BREAK), PAGE_TOP


def make_receipt(receipt: MadeReceipt) -> bytes:
    """Draws a receipt."""
    pages = _Pages()
    top = _write_header(pages, receipt)
    last = _write_items(pages, receipt, top)
    last = _write_totals(pages, receipt, last)
    _write_terms(pages, receipt, last)
    for text in receipt.extra:
        pages.drawings[0] += draw_text(*text)
    for late_text in receipt.late_extra:
        pages.drawings[-1] += draw_text(*late_text)
    scale = receipt.scale
    # The top left corner of the page stays where it is.
    matrix = b"%g 0 0 %g 0 %g cm " % (scale, scale, PAGE_HEIGHT * (1 - scale))
    drawings = [matrix + drawing for drawing in pages.drawings]
    return _resize(make_pdf(*drawings), scale)


def _resize(pdf: bytes, scale: float) -> bytes:
    """Gives the pages the size of the layout; the top edge stays where it is."""
    writer = PdfWriter(PdfReader(BytesIO(pdf)))
    width, height = (scale * length for length in PAPER)
    for page in writer.pages:
        page.mediabox = RectangleObject((0, PAGE_HEIGHT - height, width, PAGE_HEIGHT))
    resized = BytesIO()
    writer.write(resized)
    return resized.getvalue()


def _write_header(pages: _Pages, receipt: MadeReceipt) -> float:
    """Returns the top of the headers of the table."""
    pages.write_right(RIGHT, 47.77, receipt.title, TITLE)
    top = 113.95
    for line in receipt.seller_name:
        pages.write_right(RIGHT, top, line, NAME)
        top += 20.25
    top -= 1.33
    for line in receipt.seller_details:
        pages.write_right(RIGHT, top, line)
        top += LINE
    top = max(top + 18, 226.62)
    ends = [top - 12]
    if receipt.buyer:
        ends.append(pages.write_lines(LEFT, top + 3, receipt.buyer))
    for lines in filter(None, (receipt.number, receipt.day)):
        ends.append(pages.write_lines(BESIDE, top, lines))
        top = ends[-1] + 27
    return max(ends) + 28.5


def _write_headers(pages: _Pages, receipt: MadeReceipt, top: float) -> None:
    name, price, quantity, subtotal = receipt.headers
    pages.write(TABLE_LEFT, top, name)
    _write_numbers(pages, top, price, quantity, subtotal)


def _write_numbers(pages: _Pages, top: float, price: str, quantity: str, subtotal: str) -> None:
    pages.write_right(PRICE_RIGHT, top, price)
    half = measure(quantity, USUAL) / 2
    pages.write(QUANTITY_MIDDLE - half, top, quantity)
    pages.write_right(TABLE_RIGHT, top, subtotal)


def _write_items(pages: _Pages, receipt: MadeReceipt, top: float) -> float:
    """Returns the top of the first row below the items."""
    _write_headers(pages, receipt, top)
    top += 29.25
    for names, *numbers in receipt.items:
        first, *others = names
        if first.startswith(PAGE_BREAK):
            pages.start(first, top)
            _write_headers(pages, receipt, PAGE_TOP)
            top = PAGE_TOP + 29.25
        move = receipt.number_move or 0
        if receipt.is_old and receipt.number_move is None:
            move = 7.5 * len(names) - 1.5
        _write_numbers(pages, top + move, *numbers)
        pages.write(TABLE_LEFT, top, first.removeprefix(PAGE_BREAK))
        top = _write_name(pages, receipt, top, others) + 39.75
    if receipt.is_old and receipt.totals_space is None:
        return top + OLD_SPACE
    return top + (receipt.totals_space or 0)


def _write_name(pages: _Pages, receipt: MadeReceipt, top: float, names: list[str]) -> float:
    """Writes the lines below the first one, and returns the top of the last one."""
    for name in names:
        top += LINE
        if name.startswith(PAGE_BREAK):
            pages.start(name, top)
            _write_headers(pages, receipt, PAGE_TOP)
            top = PAGE_TOP + 24
        pages.write(TABLE_LEFT, top, name.removeprefix(PAGE_BREAK))
    return top


def _write_totals(pages: _Pages, receipt: MadeReceipt, top: float) -> float:
    """Returns the top of the last row."""
    distances = {"Discount": 21}
    before = top
    for index, row in enumerate(receipt.rows):
        if index:
            before += distances.get(row[0].removeprefix(PAGE_BREAK), 25.5)
        wording, before = pages.start(row[0], before)
        pages.write(receipt.totals_left, before, wording)
        pages.write_right(RIGHT, before, row[1])
    last_label, last_amount = receipt.last
    wording, last = pages.start(last_label, before + 27.44)
    pages.write(receipt.totals_left, last, wording, LAST)
    pages.write_right(RIGHT, last, last_amount, LAST)
    return last


def _write_terms(pages: _Pages, receipt: MadeReceipt, last: float) -> None:
    top = last + 49.06
    for line in receipt.terms:
        wording, top = pages.start(line, top)
        pages.write(LEFT, top, wording)
        top += LINE
