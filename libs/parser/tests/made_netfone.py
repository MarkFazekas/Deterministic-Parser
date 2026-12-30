"""Makes documents with the layout Netfone, so that a test can change one thing in them."""

from dataclasses import dataclass
from itertools import pairwise
from random import Random
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from made_pdfs import draw_text, make_pdf
from made_statements import measure

if TYPE_CHECKING:
    from collections.abc import Mapping

Lines = tuple[str, ...]
Pages = tuple[int, ...]

HEAD = 9
TERM = 7.8
USUAL = 6
# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
SELLER = 41
BUYER = 324.5
MIDDLE = 297.2
TERM_MIDDLES = (78.7, 166.25, 253.75, 341.25, 428, 515.7)
BORDERS = (35.4, 250, 290, 360, 410, 460, 510, 559.9)
LEFT = 38.2
RIGHT = 557
# Of the unit price and the amounts.
RIGHTS = (407.15, 457.15, 507.15, 557.05)
# A subtotal has only amounts.
SUM_COUNT = 3
# From the top of the line above to that of the first row.
FIRST_ROW = 16.5

CONTRACT = "contract"
PHONE = "phone"
GROUP = "group"
ITEM = "item"
DIRECT = "item of a contract"
PHONE_SUM = "sum of a phone"
CONTRACT_SUM = "sum of a contract"
ROUNDING = "rounding"
TOTAL = "total"
ANY = "any other line"
LEVELS: Mapping[str, float] = MappingProxyType(
    {
        CONTRACT: LEFT,
        PHONE: 49.45,
        GROUP: 63.65,
        ITEM: 77.85,
        DIRECT: 63.65,
        PHONE_SUM: 49.45,
        CONTRACT_SUM: LEFT,
        ROUNDING: LEFT,
        TOTAL: LEFT,
        ANY: LEFT,
    }
)
# From the top of a row, or of the last line of an item, to that of the next row. The others have the usual one.
USUAL_STEP = 11.8
STEPS: Mapping[tuple[str, str], float] = MappingProxyType(
    {
        (CONTRACT, PHONE): 14.7,
        (PHONE, GROUP): 14.7,
        (GROUP, ITEM): 9,
        (ITEM, ITEM): 9,
        (DIRECT, DIRECT): 9,
        (PHONE_SUM, PHONE): 14.8,
        (PHONE_SUM, CONTRACT_SUM): 15.3,
        (CONTRACT_SUM, CONTRACT): 18.2,
        (CONTRACT_SUM, ROUNDING): 15.3,
        (CONTRACT_SUM, TOTAL): 17.3,
    }
)


class MadeRow(NamedTuple):
    """The lines in the first column, and what stands in the others: six values of an item or three sums."""

    kind: str
    name: str
    cells: str = ""

    @property
    def texts(self) -> Lines:
        """The texts, such as those in "20|2 pcs|150|300|60|360"."""
        return tuple(self.cells.split("|")) if self.cells else ()


ROWS = (
    MadeRow(CONTRACT, "Contract LF-501 Reading room"),
    MadeRow(PHONE, "Phone number: 000000501"),
    MadeRow(GROUP, "Equipment"),
    MadeRow(ITEM, "Spare headset", "20|2 pcs|150|300|60|360"),
    MadeRow(GROUP, "Calls"),
    MadeRow(ITEM, "Swedish interpreter", "20|3:30 min|40|142|28,4|170,4"),
    MadeRow(PHONE_SUM, "000000501 total", "442|88,4|530,4"),
    MadeRow(PHONE, "Phone number: 000000502"),
    MadeRow(GROUP, "Calls"),
    MadeRow(ITEM, "Danish interpreter", "8|2 pcs|50,5|101|8,08|109,08"),
    MadeRow(PHONE_SUM, "000000502 total", "101|8,08|109,08"),
    MadeRow(CONTRACT_SUM, "Contract LF-501 total", "543|96,48|639,48"),
    MadeRow(CONTRACT, "Contract LF-502"),
    MadeRow(DIRECT, "Returned deposit", "0|1 pc|-100|-100|0|-100"),
    MadeRow(CONTRACT_SUM, "Contract LF-502 total", "-100|0|-100"),
    MadeRow(ROUNDING, "Rounding difference", "0|1 pc|-0,48|-0,48|0|-0,48"),
    MadeRow(TOTAL, "Total", "443|96|539"),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeBill:
    """What a document shows. An empty text is not drawn."""

    title: str = "INVOICE"
    customer: str = "Customer number: 700501"
    copy_note: str = "Original copy, page {page}/{count}"
    seller: Lines = (
        "Paper Lantern Test Ltd.",
        "00071 Sample City, 7 Made-up Street",
        "Bank: Pretend Bank",
        "00000000-00000071-00000000",
        "Tax number: 00000071-0-00",
    )
    contact: Lines = ("Contact:", "Phone: +000 000 0071", "E-mail: lamp@example.org", "Web: www.example.org")
    buyer: str = "Buyer:"
    buyer_lines: Lines = ("Sam Placeholder", "00501 Test Town", "5 Invented Road", "Tax number: 00000501-0-00")
    mailing: Lines = ("Sam Placeholder", "5 Invented Road", "Test Town 00501")
    terms: Lines = ("Customer no.", "Date of supply", "Invoice date", "Payment due", "Payment method", "Invoice no.")
    # A value can have several lines, such as "Transfer|to the bank".
    term_values: Lines = ("700501", "2031.05.03", "2031.05.04", "2031.05.21", "Bank transfer", "2031/000501")
    # Only the last one can have a second line, such as "Gross value|(Ft)".
    header: Lines = (
        "Description",
        "VAT (%)",
        "Quantity",
        "Unit price",
        "Net value (Ft)",
        "Tax value",
        "Gross value (Ft)",
    )
    rows: tuple[MadeRow, ...] = ROWS
    # The rows, counted from 0, before which another page starts. The number behind the last one is that of the notes.
    breaks: tuple[int, ...] = ()
    net: Lines = ("Invoice value before tax", "443")
    tax_summary: str = "Tax summary:"
    rates: tuple[Lines, ...] = (
        ("0% tax base", "-100Ft", "Tax value", "0"),
        ("8% tax base", "101Ft", "Tax value", "8"),
        ("20% tax base", "442Ft", "Tax value", "88"),
    )
    gross: Lines = ("Total invoice value:", "539")
    words: str = "that is -five hundred thirty-nine Ft-"
    payable: Lines = ("To be paid:", "539")
    footnote: str = "*Contains intermediated services"
    notice: Lines = ("Thank you for calling.", "The lamp shop is closed on Sundays.")
    legal: Lines = ("Paper Lantern Test Ltd. does not exist.", "Nobody has to pay this.")


class _Pages:
    """The texts of all pages, each drawn on its own, and the top of the last line."""

    def __init__(self, bill: MadeBill) -> None:
        self.bill = bill
        self.pages: list[list[bytes]] = []
        # The place of the page that is written.
        self.page = 0
        self.top: float = 0
        self.start()

    def start(self, *, has_table: bool = True) -> None:
        """Starts a page with the texts that each page has."""
        self.page = len(self.pages)
        self.pages.append([])
        self.top = 18.62
        if len(self.pages) == 1:
            self.top = 14.83
            _write_head(self)
        if has_table:
            self._write_header()

    def write(self, left: float, text: str, size: float = USUAL) -> None:
        if text:
            baseline = self.top + ASCENT * size
            drawing = draw_text(left, baseline, text, size)
            self.pages[self.page].append(drawing)

    def write_middle(self, middle: float, text: str, size: float = USUAL) -> None:
        left = middle - measure(text, size) / 2
        self.write(left, text, size)

    def write_right(self, right: float, text: str, size: float = USUAL) -> None:
        left = right - measure(text, size)
        self.write(left, text, size)

    def write_lines(self, top: float, left: float, lines: Lines) -> None:
        self.top = top
        for line in lines:
            self.write(left, line, HEAD)
            self.top += HEAD

    def _write_header(self) -> None:
        self.top = 38.92
        if not self.page:
            more_lines = [text.count("|") for text in self.bill.term_values]
            self.top = 271.42 + HEAD * max(more_lines)
        middles = map(_find_middle, pairwise(BORDERS))
        for middle, label in zip(middles, self.bill.header, strict=True):
            first, *others = label.split("|")
            self.write_middle(middle, first)
            for line in others:
                self.top += HEAD
                self.write_middle(middle, line)


def _find_middle(edges: tuple[float, float]) -> float:
    return sum(edges) / 2


def make_bill(bill: MadeBill, order: Pages = (), seed: int = 0) -> bytes:
    """Draws a document, or some of its pages by their numbers, and with a seed the texts in another order."""
    pages = _Pages(bill)
    _write_rows(pages)
    _write_summary(pages)
    _write_notes(pages)
    count = len(pages.pages)
    for page in range(count):
        pages.page = page
        _write_top_line(pages, count)
    if seed:
        for texts in pages.pages:
            Random(seed).shuffle(texts)  # noqa: S311 -- the order only has to be another one
    drawings = list(map(b"".join, pages.pages))
    chosen = [drawings[number - 1] for number in order]
    return make_pdf(*(chosen or drawings))


def _write_top_line(pages: _Pages, count: int) -> None:
    pages.top = 18.62 if pages.page else 14.83
    number = pages.page + 1
    copy_note = pages.bill.copy_note.format(page=number, count=count)
    pages.write_right(565, copy_note, HEAD)
    pages.write(28.75, pages.bill.customer, HEAD)


def _write_head(pages: _Pages) -> None:
    bill = pages.bill
    pages.write_middle(MIDDLE, bill.title, 12)
    pages.write_lines(44.8, 287.3, (bill.buyer,))
    pages.write_lines(44.8, BUYER, bill.buyer_lines)
    lowered = max(0, HEAD * len(bill.buyer_lines) - 48)
    pages.write_lines(134.9 + lowered, BUYER, bill.mailing)
    pages.write_lines(110.2, SELLER, bill.seller)
    pages.write_lines(pages.top + 3.9, SELLER, bill.contact)
    terms = zip(TERM_MIDDLES, bill.terms, bill.term_values, strict=True)
    for middle, label, text in terms:
        pages.top = 243.79
        for line in (label, *text.split("|")):
            pages.write_middle(middle, line, TERM)
            pages.top += HEAD


def _write_rows(pages: _Pages) -> None:
    above = ""
    for place, row in enumerate(pages.bill.rows):
        if place in pages.bill.breaks:
            pages.start()
            above = ""
        step = STEPS.get((above, row.kind), USUAL_STEP)
        pages.top += step if above else FIRST_ROW
        above = row.kind
        _write_row(pages, row)


def _write_row(pages: _Pages, row: MadeRow) -> None:
    left = LEVELS[row.kind]
    lines = row.name.split("|")
    pages.write(left, lines[0])
    amounts = row.texts
    if len(amounts) > SUM_COUNT:
        pages.write_middle(270, amounts[0])
        pages.write(292.85, amounts[1])
        amounts = amounts[2:]
    rights = RIGHTS[-len(amounts) :]
    for right, text in zip(rights, amounts, strict=False):
        pages.write_right(right, text)
    for line in lines[1:]:
        pages.top += HEAD
        pages.write(left, line)


def _write_pair(pages: _Pages, step: float, pair: Lines, size: float = USUAL) -> None:
    label, amount = pair
    pages.top += step
    pages.write(LEFT, label, size)
    pages.write_right(RIGHT, amount, size)


def _write_summary(pages: _Pages) -> None:
    bill = pages.bill
    _write_pair(pages, 13.3, bill.net)
    pages.top += 13.2
    pages.write(LEFT, bill.tax_summary)
    step = 10.5
    for label, base, vat_label, vat in bill.rates:
        pages.top += step
        step = 9
        pages.write(148.75, label)
        pages.write_right(283.65, base)
        pages.write(360.2, vat_label)
        pages.write_right(RIGHT, vat)
    _write_pair(pages, 13 if bill.rates else 15, bill.gross)
    pages.top += 11.95
    pages.write_right(RIGHT, bill.words)
    _write_pair(pages, 15.2, bill.payable, 8)


def _write_notes(pages: _Pages) -> None:
    """Writes the notes, whose distances depend on the part above them."""
    bill = pages.bill
    if len(bill.rows) in bill.breaks:
        pages.start(has_table=False)
        pages.top += 19.82
    elif bill.footnote:
        pages.top += 13.9
        pages.write(LEFT, bill.footnote, 7)
        pages.top += 11.5
    else:
        pages.top += 13.4
    for line in bill.notice:
        pages.write_middle(MIDDLE, line, 7.6)
        pages.top += HEAD
    pages.top += (12.9 - HEAD) if bill.notice else 1
    for line in bill.legal:
        pages.write(LEFT, line, 5)
        pages.top += 4.95
