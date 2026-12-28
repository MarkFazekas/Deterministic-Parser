"""Makes receipts with the layout Teachable, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import draw_text, make_pdf
from pdfminer.fontmetrics import FONT_METRICS

Lines = tuple[str, ...]
# The lines of a label, and the amount beside the first one.
Row = tuple[Lines, str]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 104.6
SECOND = 302.2
RIGHT = 497.0
MIDDLE = 300.8
NARROW = 429.5
USUAL = 10.68
LARGE = 18.69
LINE = 12
# An empty line.
SPACE = 10.5
ROW = 19.4
PART = 38.25
PAGE_BREAK = "\f"
PAGE_TOP = 60
# The metrics lack this sign.
COPYRIGHT_WIDTH = 737


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeReceipt:
    """What a receipt shows. A page break is a line of its own; an empty line leaves some space."""

    school: Lines = ("Harbour Clay School",)
    heading: Lines = ("Thanks for purchasing Glazing at Home",)
    contact: Lines = ("Contact Information", "Sam Placeholder", "sam@mill.example.com")
    addresses: Lines = (
        "Billing Info",
        "Fictional Mill Ltd",
        "7 Fictional Road",
        "Tax ID: QQ777000042",
        "",
        "Delivery Address",
        "9 Fictional Road",
    )
    order: Lines = ("Order Number: 70042", "Purchased Date: 05 Apr 2031", "Issued Date: 07 Apr 2031")
    payment: Lines = ("Payment Method", "Visa- *0010", "Sam Placeholder")
    rows: tuple[Row, ...] = (
        (("Glazing at Home (ID: 70007)",), "$81"),
        (("Discount (CLAY)",), "-$8.10"),
        (("Subtotal",), "$72.90"),
        (("Tax (10.0%)",), "$7.29"),
    )
    total: Row = (("Total (USD)",), "$80.19")
    notice: Lines = ()
    provider: Lines = ("Provider", "Harbour Clay School", "Harbour Clay Ltd")
    supplier: Lines = ("Supplier", "Teachable", "1 Platform Street", "Tax ID: ZZ000000099")
    supplier_edge: float = SECOND
    last: Lines = ("Questions about this payment? Contact Harbour Clay School", "© Harbour Clay Ltd")
    # The size of the whole print; a browser can print larger and smaller.
    scale: float = 1
    # Text at any place of the first page.
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the place of the next line."""

    def __init__(self, scale: float) -> None:
        self.drawings = [b""]
        self.page = 0
        self.baseline: float = 152
        self._scale = scale

    def write(self, left: float, text: str, size: float = USUAL) -> None:
        self.write_at((left, self.baseline, text, size))

    def write_at(self, extra: ExtraText) -> None:
        left, baseline, text, size = extra
        scale = self._scale
        place = (left * scale, baseline * scale)
        drawing = draw_text(*place, text, size * scale)
        self.drawings[self.page] += drawing

    def write_up_to(self, right: float, text: str) -> None:
        self.write(right - measure(text, USUAL), text)

    def write_centred(self, lines: Lines, size: float, distance: float) -> None:
        for line in lines:
            if line == PAGE_BREAK:
                self.break_page()
                continue
            left = MIDDLE - measure(line, size) / 2
            self.write(left, line, size)
            self.baseline += distance

    def write_columns(self, *columns: tuple[float, Lines]) -> None:
        """Writes texts side by side, and goes on below the longest one."""
        page, baseline = self.page, self.baseline
        ends = []
        for left, lines in columns:
            self._go_to((page, baseline))
            for line in lines:
                self._write_line(left, line)
            ends.append((self.page, self.baseline))
        self._go_to(max(ends))

    def break_page(self) -> None:
        self.page += 1
        self.baseline = PAGE_TOP
        if self.page == len(self.drawings):
            self.drawings.append(b"")

    def _go_to(self, place: tuple[int, float]) -> None:
        page, baseline = place
        self.page = page
        self.baseline = baseline

    def _write_line(self, left: float, line: str) -> None:
        if line == PAGE_BREAK:
            self.break_page()
            return
        if line:
            self.write(left, line)
        self.baseline += LINE if line else SPACE


def measure(text: str, size: float) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1] | {"©": COPYRIGHT_WIDTH}
    return sum(widths[letter] for letter in text) * size / 1000


def make_receipt(receipt: MadeReceipt) -> bytes:
    """Draws a receipt. A row whose amount is a page break starts a new page."""
    pages = _Pages(receipt.scale)
    for extra in receipt.extra:
        pages.write_at(extra)
    if receipt.school:
        pages.baseline = 118
        pages.write_centred(receipt.school, USUAL, LINE)
        pages.baseline += 27
    if receipt.heading:
        pages.write_centred(receipt.heading, LARGE, 26.4)
        pages.baseline += 31
    for columns in ((receipt.contact, receipt.addresses), (receipt.order, receipt.payment)):
        if any(columns):
            pages.write_columns(*zip((LEFT, SECOND), columns, strict=True))
            pages.baseline += PART - LINE
    _write_table(pages, receipt)
    _write_end(pages, receipt)
    return make_pdf(*pages.drawings)


def _write_table(pages: _Pages, receipt: MadeReceipt) -> None:
    for label, amount in receipt.rows:
        if amount == PAGE_BREAK:
            pages.break_page()
            continue
        pages.write_up_to(RIGHT, amount)
        baseline = pages.baseline
        pages.write_columns((LEFT, label))
        pages.baseline = max(baseline, pages.baseline - LINE) + ROW
    total_label, total = receipt.total
    pages.write_up_to(RIGHT, total)
    pages.baseline += 10
    pages.write_columns((LEFT, total_label))
    pages.baseline += 42.75 - LINE


def _write_end(pages: _Pages, receipt: MadeReceipt) -> None:
    if receipt.notice:
        pages.write_columns((LEFT, receipt.notice))
        pages.baseline += 25.4 - LINE
    pages.write_columns((LEFT, receipt.provider), (receipt.supplier_edge, receipt.supplier))
    pages.baseline += PART - LINE
    pages.write_centred(receipt.last, USUAL, LINE)
