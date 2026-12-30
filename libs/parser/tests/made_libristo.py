"""Makes documents with the layout Libristo, so that a test can change one thing in them."""

from dataclasses import dataclass
from random import Random
from typing import NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
Pages = tuple[int, ...]
# The left edge, the top and the text, on the first page.
ExtraText = tuple[float, float, str]

# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
USUAL = 6.75
LARGE = 9
SMALL = 5.25
CODE = 7.5
RATE = 6
TOTAL = 11.25

LEFT = 44
RIGHT = 551.4
BUYER = 45.5
SELLER_NUMBERS = 171.1
AMOUNT = 542.4
LABEL = 286.8
NEXT_LINE = 8.1
NAME = 122.7
# Of the rate and the two amounts.
RIGHTS = (421.8, 482.8, 543.8)
QUANTITY_MIDDLE = 381.8
SUMMARY_RIGHTS = (137.55, 179.65, 240.75)
# The lowest top of a row. A row that starts below it moves to the next page.
END = 745
# From the top of the summary to the total.
TO_TOTAL = 35.1
# The places of the total and of the header of the table on each page.
TOTAL_TOP = 657
FIRST_HEADER = 309.5
NEXT_HEADER = 40


def _measure(text: str, size: float) -> float:
    """Measures a text. The table of widths has no euro sign, and neither has the font, so it has no width."""
    return measure(text.replace("\N{EURO SIGN}", ""), size)


def _draw(left: float, top: float, text: str, size: float) -> bytes:
    return draw_text(left, top + ASCENT * size, text, size)


class MadeRow(NamedTuple):
    """The lines of a description, the code at its end, and the four values beside the first line."""

    names: Lines
    code: str
    cells: str
    # The space behind the picture before the first line.
    offset: float = 12.8


ITEMS = (
    MadeRow(("The Lantern Maker of Nowhere",), "9790000004818", "1|0 %|13 480,50 Ft|13 480,50 Ft"),
    MadeRow(
        ("A Short History of Paper Boats, Kites and All Other Things That Can Ever", "Float"),
        "9790000004825",
        "2|0 %|3 295,25 Ft|3 295,25 Ft",
    ),
    MadeRow(("Volume 3: The Quiet Harbour",), "9790000004832", "1|0 %|1 740,00 Ft|1 740,00 Ft"),
)
LAST_ROWS = (
    MadeRow(("Shipping - Rowing boat",), "", "1|0 %|990,30 Ft|990,30 Ft"),
    MadeRow(("Discount",), "", "1|0 %|-1 506,80 Ft|-1 506,80 Ft", 14),
    MadeRow(("Rounding",), "", "1|0 %|0,75 Ft|0,75 Ft"),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeSale:
    """What a document shows. An empty text is not drawn."""

    title: str = "Invoice"
    number: str = "#481000481"
    order_number: str = "Order number: 4100481"
    issue_date: str = "Date of issue: 2031.05.08"
    supply_date: str = "Date of supply: 2031.05.08"
    seller: Lines = ("Supplier:", "Paper Lantern Test Ltd.", "8 Invented Lane", "00081 Sample Town", "XX")
    seller_numbers: Lines = ("Company no.: 00000081", "Tax no.: XX00000081")
    registration: Lines = ("Entered in the Register of Lantern Makers of Sample Town", "under the number 81")
    buyer: Lines = ("Buyer:", "Pretend Reading Guild", "31 Pretend Road", "00313 Pretend Town", "YY")
    buyer_numbers: Lines = ("Company no.:", "00-00-000313", "Tax no.: YY00000313")
    numbers_left: float = 147.5
    delivery: Lines = ("Deliver to:", "Sam Placeholder", "57 Made-up Quay", "00575 Pretend Bay", "YY")
    delivery_left: float = 225.7
    advertisement: Lines = ("Read by lantern light.",)
    tag: Lines = ("#lantern-evening",)
    goods: str = "__:4 / Shelf D"
    recipient: Lines = ("/ Sam Placeholder",)
    carrier: str = "BOAT-3 / 4100 481"
    # A label with two lines has its second one behind a stroke.
    header: Lines = (
        *("Description", "Qty", "VAT|rate"),
        *("Total price|without VAT", "Total price|without VAT"),
    )
    items: tuple[MadeRow, ...] = ITEMS
    last_rows: tuple[MadeRow, ...] = LAST_ROWS
    summary: str = "VAT summary in \N{EURO SIGN}"
    summary_header: Lines = ("VAT rate", "Net", "VAT", "Total price")
    rate: Lines = ("0 %", "43,76 \N{EURO SIGN}", "0,00 \N{EURO SIGN}", "43,76 \N{EURO SIGN}")
    note: Lines = ("Lantern books have no tax in this made-up town, so nothing", "can be claimed back.")
    total: Lines = ("Total price without VAT", "18 000,00 Ft")
    paid: Lines = ("Paid in advance", "-18 000,00 Ft")
    due: Lines = ("Amount to pay", "0,00 Ft")
    exchange_date: str = "Exchange rate on 2031.05.08:"
    exchange_rate: str = "0.002431 \N{EURO SIGN} / 1 Ft"
    thanks: str = "Thank you!"
    contact: str = "lamp@example.org | +00 555 0481 | www.example.org"
    # From one line of the note to the next.
    note_step: float = 9
    # From the usual place of the parties to that of an order.
    raised: float = 0
    # Text at any place.
    extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The texts of all pages, each drawn on its own, and the top of the last line."""

    def __init__(self, sale: MadeSale) -> None:
        self.sale = sale
        self.pages: list[list[bytes]] = []
        self.top: float = 0

    def write(self, left: float, top: float, text: str, size: float = USUAL) -> None:
        if text:
            page = self.pages[-1]
            page.append(_draw(left, top, text, size))

    def write_right(self, right: float, top: float, text: str, size: float = USUAL) -> None:
        self.write(right - _measure(text, size), top, text, size)

    def write_middle(self, middle: float, top: float, text: str, size: float = USUAL) -> None:
        width = _measure(text, size)
        self.write(middle - width / 2, top, text, size)

    def write_lines(self, left: float, top: float, lines: Lines, step: float = NEXT_LINE) -> None:
        for place, line in enumerate(lines):
            self.write(left, top + place * step, line)

    def start(self, *, has_table: bool = True) -> None:
        """Starts a page with the texts that each page has."""
        self.top = NEXT_HEADER if self.pages else FIRST_HEADER
        self.pages.append([])
        self.write(72, 775.1, self.sale.thanks, 14.25)
        self.write_right(538.25, 781.2, self.sale.contact, CODE)
        if has_table:
            self._write_header()

    def _write_header(self) -> None:
        name, quantity, *numbers = self.sale.header
        self.write(NAME, self.top + 3.4, name, SMALL)
        self.write_middle(QUANTITY_MIDDLE, self.top + 3.4, quantity, SMALL)
        for right, label in zip(RIGHTS, numbers, strict=True):
            for place, line in enumerate(label.split("|")):
                self.write_right(right, self.top + place * 6.4, line, SMALL)


def make_sale(sale: MadeSale, order: Pages = (), seed: int = 0) -> bytes:
    """Draws a document, or some of its pages by their numbers, and with a seed the texts in another order."""
    pages = _Pages(sale)
    pages.start()
    _write_head(pages)
    _write_parties(pages)
    _write_rows(pages)
    _write_summary(pages)
    for left, top, text in sale.extra:
        drawing = _draw(left, top, text, USUAL)
        pages.pages[0].append(drawing)
    if seed:
        for texts in pages.pages:
            Random(seed).shuffle(texts)  # noqa: S311 -- the order only has to be another one
    drawings = list(map(b"".join, pages.pages))
    chosen = [drawings[number - 1] for number in order]
    return make_pdf(*(chosen or drawings))


def _write_head(pages: _Pages) -> None:
    sale = pages.sale
    pages.write_right(RIGHT, 46.4, sale.title, 12.75)
    pages.write_right(RIGHT, 63.3, sale.number, 22.5)
    pages.write_right(RIGHT, 95.6, sale.order_number)
    pages.write_right(RIGHT, 106.8 - sale.raised, sale.issue_date)
    pages.write_right(RIGHT, 114.9 - sale.raised, sale.supply_date)
    pages.write(LEFT, 286.5, sale.goods, LARGE)
    recipient, *others = sale.recipient or ("",)
    end = LEFT + _measure(sale.goods, LARGE)
    pages.write(end + 10, 286.5, recipient, LARGE)
    for place, line in enumerate(others):
        pages.write(LEFT, 297 + place * 10.8, line, LARGE)
    pages.write_right(435.2, 289, sale.carrier, LARGE)


def _write_parties(pages: _Pages) -> None:
    sale = pages.sale
    seller = 106.8 - sale.raised
    pages.write_lines(LEFT, seller, sale.seller)
    pages.write_lines(SELLER_NUMBERS, seller + NEXT_LINE, sale.seller_numbers)
    top = seller + 26.4
    for place, line in enumerate(sale.registration):
        pages.write(SELLER_NUMBERS, top + place * 6.2, line, SMALL)
    buyer = 163.7 - sale.raised
    pages.write_lines(BUYER, buyer, sale.buyer)
    pages.write_lines(sale.numbers_left, buyer + NEXT_LINE, sale.buyer_numbers)
    pages.write_lines(sale.delivery_left, buyer, sale.delivery)
    for place, line in enumerate(sale.advertisement):
        pages.write_middle(490.9, buyer + 62.2 + place * NEXT_LINE, line)
    for place, line in enumerate(sale.tag):
        top = buyer + 71 + place * 13.5
        pages.write_middle(490.9, top, line, TOTAL)


def _write_rows(pages: _Pages) -> None:
    pages.top += 29
    step: float = 0
    for row in pages.sale.items:
        _write_row(pages, row, step)
        step = 14.6
    step = 28 if step else 0
    for row in pages.sale.last_rows:
        _write_row(pages, row, step)
        step = 14.5


def _write_row(pages: _Pages, row: MadeRow, step: float) -> None:
    pages.top += step
    if pages.top + NEXT_LINE * len(row.names) > END:
        pages.start()
        pages.top += 29
    _write_cells(pages, row.cells)
    left = NAME + row.offset
    for place, line in enumerate(row.names):
        if place:
            left = NAME
            pages.top += NEXT_LINE
        pages.write(left, pages.top, line)
        left += _measure(f"{line} ", USUAL) if line else 0
    _write_code(pages, left, row.code)


def _write_cells(pages: _Pages, cells: str) -> None:
    quantity, *numbers = cells.split("|")
    top = pages.top - 0.8
    pages.write_middle(QUANTITY_MIDDLE, top, quantity)
    for right, number in zip(RIGHTS, numbers, strict=False):
        pages.write_right(right, top, number)


def _write_code(pages: _Pages, left: float, code: str) -> None:
    """Writes a code, whose last three signs are larger, on the same baseline."""
    start = code[:-3]
    pages.write(left, pages.top, start)
    left += _measure(start, USUAL)
    larger = ASCENT * (CODE - USUAL)
    end = code[-3:]
    pages.write(left, pages.top - larger, end, CODE)


def _write_summary(pages: _Pages) -> None:
    """Writes the block at its place, or at the top of another page if the rows reach into it."""
    sale = pages.sale
    top: float = TOTAL_TOP
    if pages.top > TOTAL_TOP - TO_TOTAL - 10:
        pages.start(has_table=False)
        top = NEXT_HEADER + TO_TOTAL
    pages.write(47.8, top - TO_TOTAL, sale.summary, LARGE)
    _write_vat(pages, sale.summary_header, top - 5.1, SMALL)
    _write_vat(pages, sale.rate, top + 11.5, USUAL)
    pages.write_lines(LEFT, top + 34.15, sale.note, sale.note_step)
    _write_totals(pages, top)


def _write_vat(pages: _Pages, texts: Lines, top: float, size: float) -> None:
    first, *others = texts or ("",)
    pages.write(49.25, top, first, size)
    for right, text in zip(SUMMARY_RIGHTS, others, strict=False):
        pages.write_right(right, top, text, size)


def _write_pair(pages: _Pages, pair: Lines, top: float, size: float) -> None:
    label, amount = pair
    pages.write(LABEL, top, label, size)
    pages.write_right(AMOUNT, top, amount, size)


def _write_totals(pages: _Pages, top: float) -> None:
    _write_pair(pages, pages.sale.total, top, TOTAL)
    _write_pair(pages, pages.sale.paid, top + 32.45, LARGE)
    _write_pair(pages, pages.sale.due, top + 47.45, LARGE)
    pages.write_right(AMOUNT, top + 67.6, pages.sale.exchange_date, RATE)
    pages.write_right(AMOUNT, top + 82.7, pages.sale.exchange_rate, RATE)
