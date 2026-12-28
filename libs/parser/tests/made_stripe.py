"""Makes invoices and receipts with the layout Stripe, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# A label with its value or its amount.
MadePair = tuple[str, str]
# The lines of a description, a quantity, a unit price, a tax rate and an amount.
MadeItem = tuple[Lines, str, str, str, str]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

UNIT = 9
LEFT = 20
RIGHT = LEFT + 61.33 * UNIT
BUYER = LEFT + 24.53 * UNIT
BRAND = LEFT + 28 * UNIT
DELIVERY = LEFT + 42.93 * UNIT
TOTALS = LEFT + 30.67 * UNIT
DETAILS = LEFT + 8.2 * UNIT
LARGE = 2 * UNIT
MEDIUM = 1.5 * UNIT
SMALL = 7.5
MARK = 5.4
PAGE_BREAK = "\f"
# How far the baseline of Helvetica is below its top, as a part of the size.
ASCENT = 0.718
FOOTER = 748


@dataclass(frozen=True, slots=True, kw_only=True)
class Design:
    """The places in which the documents of several years differ."""

    # The right edges of the quantity, the unit price and the tax rate, or their left edges.
    columns: tuple[float, float, float] = (385, 455, 500)
    is_aligned_left: bool = False
    total_line: float = 2.42
    # From the last item to the totals.
    to_totals: float = 3.67
    # From the totals to the notes, the sentence about the tax and the bank details.
    below_totals: tuple[float, float, float] = (4.42, 5.46, 6.33)
    below_name: float = 1.5


WIDE = Design()
LEFT_ALIGNED = Design(columns=(296, 360, 440), is_aligned_left=True)
NARROW_TOTALS = (4, 5.04, 5.92)
NARROW = Design(total_line=1.58, to_totals=3.25, below_totals=NARROW_TOTALS, below_name=1.83)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeReceipt:
    """What a document shows. A line that starts with a page break is the first one of the next page."""

    design: Design = WIDE
    title: str = "Invoice"
    brand: Lines = ("Maple Test Lessons",)
    numbers: tuple[MadePair, ...] = (
        ("Invoice number", "MT-501"),
        ("Date of issue", "May 23, 2031"),
        ("Date due", "June 6, 2031"),
        ("Project", "Clay"),
    )
    seller: Lines = ("Maple Test Lessons", "8 Invented Lane", "Placeholder Town")
    seller_tax_ids: Lines = ("QQ VAT QQ000",)
    buyer_label: str = "Bill to"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere")
    delivery_label: str = "Ship to"
    delivery: Lines = ("Back door",)
    headline: str = "$90.04 USD due June 6, 2031"
    link: str = "Pay online"
    memo: Lines = ("Bring an apron.",)
    # The columns; the one of the tax may be missing.
    header: Lines = ("Description", "Qty", "Unit price", "Tax", "Amount")
    # A line above the header, with a text for each number.
    upper_header: Lines = ()
    items: tuple[MadeItem, ...] = (
        (("Pottery lesson", "May 23\N{EN DASH}Jun 23, 2031"), "2", "$40.00", "0%", "$80.00"),
        (("Clay",), "3", "$7.10", "0%", "$21.30"),
    )
    # The small number behind the tax rates.
    mark: str = "[1]"
    totals: tuple[MadePair, ...] = (
        ("Subtotal", "$101.30"),
        ("WELCOME (10% off)", "-$10.13"),
        ("SPRING ($7.80 off)", "-$7.80"),
        ("Total excluding tax", "$83.37"),
        ("QQ VAT (8% on $83.37)", "$6.67"),
        ("Total", "$90.04"),
        ("Amount due", "$90.04 USD"),
    )
    notes: Lines = ("Nothing here is real.",)
    tax_note: str = "[1] A pretend sentence about the tax"
    bank_heading: str = "Pay $90.04 with a bank transfer"
    bank_text: Lines = ("Transfers can take some time.",)
    bank: tuple[MadePair, ...] = ()
    payment_heading: str = "Payment history"
    # The labels of the columns, and the payments.
    payments: tuple[Lines, ...] = ()
    notice: Lines = ()
    footer: str = "MT-501 \N{MIDDLE DOT} $90.04 USD due June 6, 2031"
    # Counted from 0.
    pages_without_footer: tuple[int, ...] = ()
    page_number: str = "Page {page} of {count}"
    # Text at any place of the first page.
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top of the last line."""

    def __init__(self) -> None:
        self.drawings = [b""]
        self.top: float = 0

    def write(self, left: float, text: str, size: float = UNIT) -> None:
        if text:
            baseline = self.top + ASCENT * size
            self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, text: str, size: float = UNIT) -> None:
        self.write(right - measure(text, size), text, size)

    def go_down(self, distance: float) -> None:
        self.top += distance * UNIT

    def write_line(self, distance: float, text: str, size: float = UNIT) -> None:
        """Writes a line of a text that may start a new page."""
        self.go_on(distance, text)
        self.write(LEFT, text.removeprefix(PAGE_BREAK), size)

    def go_on(self, distance: float, text: str) -> None:
        if text.startswith(PAGE_BREAK):
            self.start_page()
        else:
            self.go_down(distance)

    def start_page(self) -> None:
        self.drawings.append(b"")
        self.top = 33


def make_receipt(receipt: MadeReceipt, page: bytes = b"") -> bytes:
    """Draws a document; `page` adds entries to each page."""
    pages = _Pages()
    _write_top(pages, receipt)
    _write_table(pages, receipt)
    _write_totals(pages, receipt)
    _write_closing(pages, receipt)
    for extra in receipt.extra:
        pages.drawings[0] += draw_text(*extra)
    count = len(pages.drawings)
    for index in range(count):
        number = receipt.page_number.format(page=index + 1, count=count)
        footer = "" if index in receipt.pages_without_footer else receipt.footer
        pages.drawings[index] += _draw_footer(footer, number)
    return make_pdf(*pages.drawings, page=page)


def _draw_footer(footer: str, number: str) -> bytes:
    last = _Pages()
    last.top = FOOTER
    last.write(LEFT, footer, SMALL)
    last.write_up_to(RIGHT, number, SMALL)
    return last.drawings[0]


def _write_top(pages: _Pages, receipt: MadeReceipt) -> None:
    pages.top = 34
    pages.write(LEFT, receipt.title, LARGE)
    _write_brand(pages, receipt.brand)
    pages.top = 34 + 4.09 * UNIT
    for label, printed in receipt.numbers:
        pages.write(LEFT, label)
        pages.write(DETAILS, printed)
        pages.go_down(1.5)
    pages.go_down(1.67 if receipt.numbers else 0)
    _write_parties(pages, receipt)
    _write_middle(pages, receipt)


def _write_middle(pages: _Pages, receipt: MadeReceipt) -> None:
    """Writes what is between the parties and the table."""
    pages.write_line(4.04, receipt.headline, MEDIUM)
    if receipt.title != "Receipt":
        pages.write_line(2.75, receipt.link)
    distance = 2.75
    for line in receipt.memo:
        pages.write_line(distance, line)
        distance = 1.5
    pages.go_down(4.04 if receipt.memo else 4.5)


def _write_brand(pages: _Pages, brand: Lines) -> None:
    """Writes a short name up to the right edge, and a longer one in lines that start together."""
    if len(brand) == 1:
        pages.write_up_to(RIGHT, brand[0], LARGE)
        return
    for line in brand:
        pages.write(BRAND, line, LARGE)
        pages.go_down(2.58)


def _write_parties(pages: _Pages, receipt: MadeReceipt) -> None:
    ends = [_write_seller(pages, receipt)]
    columns = (
        (BUYER, receipt.buyer_label, receipt.buyer),
        (DELIVERY, receipt.delivery_label, receipt.delivery),
    )
    distance = receipt.design.below_name
    for left, label, lines in columns:
        if label:
            end = _write_column(pages, left, (label, *lines), distance)
            ends.append(end)
    pages.top = max(ends)


def _write_seller(pages: _Pages, receipt: MadeReceipt) -> float:
    """Writes the seller, and returns the top of its last line."""
    start = pages.top
    end = _write_column(pages, LEFT, receipt.seller, receipt.design.below_name)
    if receipt.seller_tax_ids:
        pages.top = end + 1.92 * UNIT
        end = _write_column(pages, LEFT, receipt.seller_tax_ids, 1.5)
    pages.top = start
    return end


def _write_column(pages: _Pages, left: float, lines: Lines, below_first: float) -> float:
    """Writes lines below each other, goes back up, and returns the top of the last one."""
    start = pages.top
    end = start
    distance = below_first
    for line in lines:
        end = pages.top
        pages.write(left, line)
        pages.go_down(distance)
        distance = 1.5
    pages.top = start
    return end


def _write_table(pages: _Pages, receipt: MadeReceipt) -> None:
    _write_header(pages, receipt)
    distance = 2.29
    for description, *numbers in receipt.items:
        first, *others = description
        if first.startswith(PAGE_BREAK):
            pages.start_page()
            _write_header(pages, receipt)
            distance = 2.29
        pages.go_down(distance)
        pages.write(LEFT, first.removeprefix(PAGE_BREAK))
        _write_cells(pages, receipt, tuple(numbers), UNIT)
        for line in others:
            pages.go_down(1.5)
            pages.write(LEFT, line)
        distance = 3.67


def _write_header(pages: _Pages, receipt: MadeReceipt) -> None:
    label, *others = receipt.header
    if receipt.upper_header:
        pages.go_down(-1)
        _write_cells(pages, receipt, receipt.upper_header, SMALL)
        pages.go_down(1)
    pages.write(LEFT, label, SMALL)
    _write_cells(pages, receipt, tuple(others), SMALL)


def _write_cells(pages: _Pages, receipt: MadeReceipt, cells: Lines, size: float) -> None:
    """Writes the cells of the numbers, and the mark behind a tax rate. Without a tax there is no column for it."""
    *numbers, amount = cells
    pages.write_up_to(RIGHT, amount, size)
    design = receipt.design
    if len(receipt.header) < 5:
        numbers = numbers[:2]
    for place, number in zip(design.columns, numbers, strict=False):
        mark = receipt.mark if number.endswith("%") else ""
        width = measure(number, size)
        end = place - measure(mark, MARK)
        left = place if design.is_aligned_left else end - width
        pages.write(left, number, size)
        pages.go_down(-0.2)
        pages.write(left + width, mark, MARK)
        pages.go_down(0.2)


def _write_totals(pages: _Pages, receipt: MadeReceipt) -> None:
    distance = receipt.design.to_totals if receipt.items else 2.2
    for label, amount in receipt.totals:
        pages.go_on(distance, label)
        distance = receipt.design.total_line
        pages.write_up_to(RIGHT, amount)
        first, *others = label.removeprefix(PAGE_BREAK).split("\n")
        pages.write(TOTALS, first)
        for line in others:
            pages.go_down(1.5)
            pages.write(TOTALS, line)


def _write_closing(pages: _Pages, receipt: MadeReceipt) -> None:
    distance, to_tax_note, to_bank = receipt.design.below_totals
    for line in receipt.notes:
        pages.write_line(distance, line)
        distance = 1.5
    if receipt.tax_note:
        distance = 2.46 if receipt.notes else to_tax_note
        pages.write_line(distance, receipt.tax_note, SMALL)
    if receipt.bank:
        _write_bank(pages, receipt, 3.42 if receipt.notes else to_bank)
    if receipt.payments:
        _write_payments(pages, receipt)
    pages.top = FOOTER - 2.68 * UNIT
    for note in reversed(receipt.notice):
        pages.write(LEFT, note, SMALL)
        pages.go_down(-1.17)


def _write_payments(pages: _Pages, receipt: MadeReceipt) -> None:
    pages.write_line(3.83 if receipt.tax_note else 4.04, receipt.payment_heading, MEDIUM)
    header, *payments = receipt.payments
    pages.go_down(4.51)
    _write_payment(pages, header, SMALL)
    distance = 2.29
    for payment in payments:
        pages.go_down(distance)
        _write_payment(pages, payment, UNIT)
        distance = 3.67


def _write_bank(pages: _Pages, receipt: MadeReceipt, distance: float) -> None:
    pages.write_line(distance, receipt.bank_heading)
    for line in receipt.bank_text:
        pages.write_line(1.5, line)
    distance = 1.92
    for label, printed in receipt.bank:
        pages.write_line(distance, label)
        pages.write(DETAILS, printed)
        distance = 1.5


def _write_payment(pages: _Pages, cells: Lines, size: float) -> None:
    method, day, amount, number = cells
    pages.write(LEFT, method, size)
    pages.write(310, day, size)
    pages.write(410, amount, size)
    pages.write_up_to(RIGHT, number, size)
