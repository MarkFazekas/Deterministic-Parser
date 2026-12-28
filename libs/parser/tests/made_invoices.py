"""Makes invoices with the layout of the Wise web generator, so that a test can change one thing in them."""

from dataclasses import dataclass, field

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf, move_down
from pdfminer.fontmetrics import FONT_METRICS

Texts = tuple[str, ...]
# A new page starts at each `None`.
Lines = tuple[str | None, ...]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFTS = (54, 179, 303)
RIGHTS = (457, 542)
TOTAL_LABEL = 383
LINE = 11.5
HEADING = 17
# The lowest baseline of a page, from its end.
LAST_BASELINE = 28
# The part of the space above a page that a browser does not scale.
PAPER_MARGIN = 25.5


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What an invoice shows; a new page starts at each `None`.

    The first page stands so low that it is full where the second one starts.
    """

    title: str = "Invoice"
    labels: Texts = ("INVOICE NUMBER", "DATE OF ISSUE", "DUE DATE", "BILLED TO", "FROM", "PURCHASE ORDER")
    label_size: float = 8
    top_texts: Texts = ("A-17", "27/12/2026", "11/01/2027")
    buyer: Lines = ("Sample Buyer Inc.", "1 Example Street")
    seller: Texts = ("Sample Seller LLC",)
    purchase_order: Texts = ("PO-5",)
    header: Texts = ("Description", "Unit cost", "QTY", "Amount")
    items: tuple[Texts | None, ...] = (("Garden chair", "40", "2", "80"), ("Cushion", "12.5", "1", "12.5"))
    rows: tuple[tuple[str, str], ...] = (
        ("SUBTOTAL", "$ 92.50"),
        ("DISCOUNT", "$ -10"),
        ("(TAX RATE)", "10 %"),
        ("TAX", "$ 8.25"),
        ("SHIPPING", "$ 5"),
    )
    total: tuple[str, str] = ("INVOICE TOTAL", "US$ 95.75")
    # The first line is the label.
    terms: Lines = ("TERMS", "Payment is due within 15 days.")
    bank: Lines = ("BANK ACCOUNT DETAILS", "Example Bank", "Account number: 000")
    # Text at any place of the first page.
    extra: tuple[ExtraText, ...] = ()
    # The right edge of the column, which depends on the width of the page.
    unit_cost_right: float = 371
    # The size of the print, as in the dialog of a browser.
    scale: float = 1
    # The space that is left at the end of the first page, in points.
    room: float = 0
    # The first baseline of the later pages. The space above it is scaled only in part.
    next_top: float = 50
    # Text that a browser adds to every page, with `{number}` and `{count}` for the page number. It is never scaled.
    added: tuple[ExtraText, ...] = ()


@dataclass(slots=True)
class _Pages:
    """The drawings of the pages so far."""

    # The last baseline of a full page before it is scaled.
    end: float
    # The first baseline of a later page before it is scaled.
    start: float
    drawings: list[bytes] = field(default_factory=lambda: [b""])

    def add(self, last_baseline: float) -> None:
        """Starts a page. The last line above it is at the end of its page, if that is the first one."""
        if len(self.drawings) == 1:
            distance = self.end - last_baseline
            self.drawings[0] = move_down(self.drawings[0], distance)
        self.drawings.append(b"")

    def write(self, left: float, baseline: float, text: str, size: float = 10) -> None:
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, baseline: float, text: str, size: float = 10) -> None:
        widths = FONT_METRICS["Helvetica"][1]
        width = sum(widths[letter] for letter in text) * size
        self.write(right - width / 1000, baseline, text, size)


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws an invoice."""
    paper_end = PAGE_HEIGHT - LAST_BASELINE - invoice.room
    # A smaller print has the same margin of the paper.
    margin = PAPER_MARGIN / invoice.scale - PAPER_MARGIN
    pages = _Pages(paper_end / invoice.scale, invoice.next_top + margin)
    for extra in invoice.extra:
        pages.write(*extra)
    baseline = _write_top(pages, invoice)
    baseline = _write_items(pages, invoice, baseline + 40)
    _write_closing(pages, invoice, baseline + 45)
    return make_pdf(*_print_pages(pages.drawings, invoice))


def _print_pages(drawings: list[bytes], invoice: MadeInvoice) -> list[bytes]:
    """Scales the pages towards their top left corner and adds what a browser adds."""
    scale = invoice.scale
    top = PAGE_HEIGHT * (1 - scale)
    start = b"q %g 0 0 %g 0 %g cm " % (scale, scale, top)
    count = len(drawings)
    printed = []
    for number, drawing in enumerate(drawings, start=1):
        added = _draw_added(invoice, number, count)
        printed.append(b"".join((start, drawing, b"Q ", added)))
    return printed


def _draw_added(invoice: MadeInvoice, number: int, count: int) -> bytes:
    drawn = []
    for left, baseline, text, size in invoice.added:
        numbered = text.format(number=number, count=count)
        drawn.append(draw_text(left, baseline, numbered, size))
    return b"".join(drawn)


def _write_top(pages: _Pages, invoice: MadeInvoice) -> float:
    pages.write(LEFTS[0], 45, invoice.title, 24)
    size = invoice.label_size
    for left, label in zip(LEFTS * 2, invoice.labels, strict=False):
        is_second = label in invoice.labels[3:]
        pages.write(left, 144 if is_second else 90, label, size)
    for left, text in zip(LEFTS, invoice.top_texts, strict=False):
        pages.write(left, 109, text)
    _write_lines(pages, LEFTS[1], 163, invoice.seller)
    _write_lines(pages, LEFTS[2], 163, invoice.purchase_order)
    return _write_lines(pages, LEFTS[0], 163, invoice.buyer)


def _write_items(pages: _Pages, invoice: MadeInvoice, baseline: float) -> float:
    _write_row(pages, baseline, invoice.header, invoice.unit_cost_right)
    baseline += 28
    for item in invoice.items:
        if item is None:
            pages.add(baseline - 13.5)
            _write_row(pages, pages.start, invoice.header, invoice.unit_cost_right)
            baseline = pages.start + HEADING + 11
        else:
            # A line that continues the item above it is nearer.
            baseline -= 3 if len(item) == 1 else 0
            _write_row(pages, baseline, item, invoice.unit_cost_right)
            baseline += 13.5
    return baseline


def _write_row(pages: _Pages, baseline: float, texts: Texts, unit_cost_right: float) -> None:
    description, *numbers = texts
    pages.write(LEFTS[0], baseline, description)
    for right, number in zip((unit_cost_right, *RIGHTS), numbers, strict=False):
        pages.write_up_to(right, baseline, number)


def _write_closing(pages: _Pages, invoice: MadeInvoice, baseline: float) -> None:
    end = baseline
    for label, amount in invoice.rows:
        pages.write(TOTAL_LABEL, end, label)
        pages.write_up_to(RIGHTS[-1], end, amount)
        end += HEADING
    total_label, total = invoice.total
    pages.write_up_to(RIGHTS[-1], end + 43, total_label)
    pages.write_up_to(RIGHTS[-1], end + 60, total, 12)
    below = _write_block(pages, baseline, invoice.terms)
    if None not in invoice.terms:
        below = max(below, end + 100)
    _write_block(pages, below, invoice.bank)


def _write_block(pages: _Pages, baseline: float, lines: Lines) -> float:
    """Writes a label and the text below it."""
    if not lines:
        return baseline
    if lines[0] is None:
        pages.add(baseline - 30 - LINE)
        return _write_block(pages, pages.start, lines[1:])
    label, *text = lines
    left = LEFTS[0]
    _write_lines(pages, left, baseline, (label,))
    return _write_lines(pages, left, baseline + HEADING, tuple(text)) + 30


def _write_lines(pages: _Pages, left: float, baseline: float, lines: Lines) -> float:
    """Writes lines and returns the place of the next one."""
    for line in lines:
        if line is None:
            pages.add(baseline - LINE)
            baseline = pages.start
        else:
            pages.write(left, baseline, line)
            baseline += LINE
    return baseline
