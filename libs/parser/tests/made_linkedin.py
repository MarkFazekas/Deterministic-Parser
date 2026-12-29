"""Makes invoices with the layout LinkedIn, so that a test can change one thing in them."""

from dataclasses import dataclass, replace
from io import BytesIO
from types import MappingProxyType
from typing import TYPE_CHECKING

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from made_statements import measure
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

Lines = tuple[str, ...]
# The label and the lines of its value; without a label, the column is empty.
MadeCell = tuple[str, Lines]
# The label and the amount.
MadeTotal = tuple[str, str]
# The page, the left edge, the top, the text and its size.
ExtraText = tuple[int, float, float, str, float]

PAPER = (612, 792)
LEFTS = (21, 163.875, 306.75, 449.625)
COLUMN = 141.4
LABEL_SPACE = 17.4
BOX = 315
FOOTER = 21.5
RIGHT = 584.25
NUMBER_RIGHT = 590.5
ITEM_LEFT = 27.75
DESCRIPTION = 70
RATE = 320
QUANTITY = 415
TOTALS = 390
LARGE = 16
HEADING = 14
USUAL = 12
SMALL = 10
LINE = 14.4
PARAGRAPH = 22.5
# The top of a text is this part of its size above its baseline.
ASCENT = 0.793
TITLE_TOP = 28.25
TITLE_LINE = 19.2
NUMBER_TOP = 759.75
FOOTER_SPACE = 15.75
ROW_SPACE = 27.75
EMPTY: MadeCell = ("", ())


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeItem:
    """A row of the table. Its number is that of its place, if it has no other one."""

    name: Lines
    # Each line is a paragraph.
    details: Lines = ()
    rate: str
    quantity: str
    price: str
    number: str | None = None


WORKSHOP = MadeItem(
    name=("Bakery Workshop",), details=("May 4 to June 3, 2031",), rate="EUR70.25", quantity="2", price="EUR140.50"
)
APRON = MadeItem(name=("Apron",), rate="EUR9.50", quantity="1", price="EUR9.50")
REBATE = MadeItem(name=("Rebate for early bakers",), rate="-", quantity="-", price="-EUR30.00")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeInvoice:
    """What an invoice shows."""

    title: Lines = ("Tax Invoice from Maple Test Ltd.",)
    first_row: tuple[MadeCell, ...] = (
        ("Effective Date", ("5/4/2031",)),
        ("Transaction ID", ("T00771",)),
        ("Invoice Number", ("88000771",)),
        ("Purchaser Email", ("sam@maple.example",)),
    )
    second_row: tuple[MadeCell, ...] = (
        ("Amount", ("EUR144.00",)),
        ("Transaction Date", ("5/16/2031",)),
        ("Billing Frequency", ("Weekly",)),
        ("Payment Method", ("CARD ****0000",)),
    )
    # The name and the place are two paragraphs.
    buyer: tuple[str, Lines, Lines] | None = ("Billed To", ("Sam Placeholder",), ("00700, Nowhere",))
    tax_id: MadeCell = ("Customer Tax ID", ("VAT: ZZ00700",))
    box: Lines = ("Placeholder Bakery", "8 Invented Lane", "00700 Nowhere")
    summary: str = "Summary"
    headers: Lines = ("Item", "Description", "Rate", "Quantity", "Price")
    items: tuple[MadeItem, ...] = (WORKSHOP, APRON, REBATE)
    totals: tuple[MadeTotal, ...] = (
        ("Subtotal :", "EUR120.00"),
        ("VAT : 20%", "EUR24.00"),
        ("Total :", "EUR144.00"),
        ("Payment :", "EUR144.00"),
        ("Balance :", "EUR0.00"),
    )
    # Each of them is a paragraph.
    notes: tuple[Lines, ...] = (
        ("The plan renews every week, and we charge the same card", "until somebody ends it."),
        ("A cake is a part of it.",),
        ("Write to help@maple.example with any question.",),
    )
    address: Lines = ("Maple Test Ltd., 5 Invented Square, Nowhere",)
    vat: Lines = ("VAT: ZZ00500",)
    page_number: str = "Page {page} of {count}"
    # Where a later page differs from the first one: its number and the title, the address and the VAT number.
    other_frames: Mapping[int, tuple[Lines, Lines, Lines]] = MappingProxyType({})
    # The space that is added above the row of the amount, that of the buyer and the heading of the table.
    moves: tuple[float, float, float] = (0, 0, 0)
    # More space below the headers of the table, above the totals, and at the start of the page of the totals.
    totals_move: float = 0
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far. Places are the tops of the texts."""

    def __init__(self, invoice: MadeInvoice) -> None:
        self.drawings: list[bytes] = [b""]
        self.end = NUMBER_TOP - FOOTER_SPACE
        if invoice.vat:
            self.end -= LINE * (len(invoice.vat) - 1)
        if invoice.address:
            self.end -= 7.6 + LINE * len(invoice.address)
        title_end = TITLE_TOP + TITLE_LINE * len(invoice.title)
        self.start = max(80.75, title_end + 10.05)

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        self.drawings[-1] += _draw_lines(left, top, (text,), size)

    def write_right(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), top, text, size)

    def write_lines(self, left: float, top: float, lines: Lines) -> float:
        """Returns the top of the last line."""
        self.drawings[-1] += _draw_lines(left, top, lines)
        end = top + LINE * len(lines)
        return max(end - LINE, top)

    def has_room(self, top: float, height: float) -> bool:
        return top + height <= self.end

    def break_page(self) -> None:
        self.drawings.append(b"")


def wrap_code(text: str, width: float = COLUMN, size: float = USUAL) -> Lines:
    """Breaks a text without spaces where the next letter does not fit."""
    lines = [""]
    for letter in text:
        if measure(lines[-1] + letter, size) > width:
            lines.append("")
        lines[-1] += letter
    return tuple(lines)


def make_invoice(invoice: MadeInvoice) -> bytes:
    """Draws an invoice. A row of the table moves to the next page if it does not fit."""
    pages = _Pages(invoice)
    top = _write_top(pages, invoice)
    top = _write_table(pages, invoice, top)
    _write_totals(pages, invoice, top)
    pages.break_page()
    _write_notes(pages, invoice)
    count = len(pages.drawings)
    for number in range(1, count + 1):
        pages.drawings[number - 1] += _draw_frame(invoice, number, count)
    for page, *place, text, size in invoice.extra:
        left, top = place
        drawing = _draw_lines(left, top, (text,), size)
        pages.drawings[page - 1] += drawing
    return _resize(make_pdf(*pages.drawings))


def _resize(pdf: bytes) -> bytes:
    writer = PdfWriter(PdfReader(BytesIO(pdf)))
    width, height = PAPER
    for page in writer.pages:
        page.mediabox = RectangleObject((0, PAGE_HEIGHT - height, width, PAGE_HEIGHT))
    resized = BytesIO()
    writer.write(resized)
    return resized.getvalue()


def _draw_frame(invoice: MadeInvoice, page: int, count: int) -> bytes:
    """Draws the title and the footer."""
    usual = (invoice.title, invoice.address, invoice.vat)
    title, address, vat = invoice.other_frames.get(page, usual)
    number = invoice.page_number.format(page=page, count=count)
    frame = _draw_lines(62.5, TITLE_TOP, title, LARGE, TITLE_LINE)
    frame += _draw_lines(NUMBER_RIGHT - measure(number, USUAL), NUMBER_TOP, (number,))
    vat_height = LINE * max(len(vat) - 1, 0)
    vat_top = NUMBER_TOP - vat_height
    # Without a VAT number, the address stands as high above the page number.
    address_top = vat_top - 7.35 - LINE * len(address)
    frame += _draw_lines(FOOTER, vat_top, vat)
    return frame + _draw_lines(FOOTER, address_top, address)


def _draw_lines(left: float, top: float, lines: Lines, size: float = USUAL, distance: float = LINE) -> bytes:
    drawing = b""
    baseline = top + ASCENT * size
    for line in lines:
        drawing += draw_text(left, baseline, line, size)
        baseline += distance
    return drawing


def _write_row(pages: _Pages, cells: Sequence[MadeCell], top: float) -> float:
    """Returns the top of the lowest line."""
    ends = [top]
    for left, (label, lines) in zip(LEFTS, cells, strict=False):
        if label:
            pages.write(left, top, label)
            ends.append(pages.write_lines(left, top + LABEL_SPACE, lines))
    return max(ends)


def _write_top(pages: _Pages, invoice: MadeInvoice) -> float:
    """Returns the top of the heading of the table."""
    first_move, second_move, third_move = invoice.moves
    labels = [label for label, _ in invoice.first_row]
    top = pages.start + 69.25
    if any(labels):
        top = _write_row(pages, invoice.first_row, pages.start + 12.25) + 71.7
    end = _write_row(pages, invoice.second_row, top + first_move)
    return _write_parties(pages, invoice, end + 60.3 + second_move) + third_move


def _write_parties(pages: _Pages, invoice: MadeInvoice, top: float) -> float:
    ends = [top + 40.45]
    if invoice.buyer:
        label, name, place = invoice.buyer
        last = _write_row(pages, ((label, name),), top)
        if place:
            last = pages.write_lines(LEFTS[0], last + 23.3, place)
        ends.append(last + 55)
    if invoice.tax_id[0]:
        last = _write_row(pages, (EMPTY, invoice.tax_id), top)
        ends.append(last + 55)
    if invoice.box:
        box_top = top + 9.75
        last = pages.write_lines(BOX, box_top, invoice.box)
        # The box is at least a little higher than three lines.
        least = box_top + 2 * LINE + 67.5
        ends.append(max(last + 64.4, least))
    return max(ends)


def _write_headers(pages: _Pages, invoice: MadeInvoice, top: float) -> None:
    *headers, price = invoice.headers
    lefts = (ITEM_LEFT, DESCRIPTION, RATE, QUANTITY)
    for left, header in zip(lefts, headers, strict=True):
        pages.write(left + 0.75, top, header, SMALL)
    pages.write_right(RIGHT, top, price, SMALL)


def _start_table(pages: _Pages, invoice: MadeInvoice) -> float:
    """Starts a page with the headers, and returns their top."""
    pages.break_page()
    top = pages.start + 8.25
    _write_headers(pages, invoice, top)
    return top


def _write_table(pages: _Pages, invoice: MadeInvoice, top: float) -> float:
    """Returns the top of the first row of the totals."""
    if not pages.has_room(top, 80):
        pages.break_page()
        top = pages.start + 1.25
    pages.write(20.25, top, invoice.summary, HEADING)
    top += 35.7
    _write_headers(pages, invoice, top)
    if not invoice.items:
        return top + 40.75
    top += 34.5
    for index, item in enumerate(invoice.items, start=1):
        if not pages.has_room(top, _measure_height(item) + 2 * USUAL):
            top = _start_table(pages, invoice) + 30.25
        numbered = item if item.number else replace(item, number=str(index))
        top = _write_item(pages, invoice, numbered, top)
    return top + 10.55


def _measure_height(item: MadeItem) -> float:
    """Returns the distance between the first and the last line of a row."""
    name_height = LINE * (len(item.name) - 1)
    return name_height + PARAGRAPH * len(item.details)


def _write_item(pages: _Pages, invoice: MadeInvoice, item: MadeItem, top: float) -> float:
    """Returns the top of the next row."""
    height = _measure_height(item)
    space = 0.75 if item.details else 3.75
    level = top
    if pages.has_room(top, height + 2 * USUAL):
        level += height / 2 + space
    pages.write(ITEM_LEFT, level, item.number or "")
    pages.write(RATE, level, item.rate)
    pages.write(QUANTITY, level, item.quantity)
    pages.write_right(RIGHT, level, item.price)
    top = pages.write_lines(DESCRIPTION, top, item.name)
    for detail in item.details:
        top += PARAGRAPH
        if not pages.has_room(top, USUAL):
            top = _start_table(pages, invoice) + 23.5
        pages.write(DESCRIPTION, top, detail)
    return top + ROW_SPACE + 2 * space


def _write_totals(pages: _Pages, invoice: MadeInvoice, top: float) -> None:
    if not pages.has_room(top, 140):
        pages.break_page()
        top = pages.start + 14.5
    top += invoice.totals_move
    for index, (label, amount) in enumerate(invoice.totals):
        # The payment stands further away.
        distance = 33.4 if index == 3 else 23.4
        top += distance if index else 0
        pages.write(TOTALS, top, label)
        pages.write_right(RIGHT, top, amount)


def _write_notes(pages: _Pages, invoice: MadeInvoice) -> None:
    top = pages.start
    for paragraph in invoice.notes:
        for line in paragraph:
            pages.write(20.25, top, line, SMALL)
            top += 12
        top += 6
