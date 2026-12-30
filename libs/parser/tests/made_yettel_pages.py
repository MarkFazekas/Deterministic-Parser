"""Draws the texts of made phone bills with the layout Yettel."""

from collections import Counter
from dataclasses import dataclass, field
from itertools import batched, chain, repeat
from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from made_pdfs import draw_text
from made_yettel_amounts import PHONES, Lines, MadePhone
from pdfminer.fontmetrics import FONT_METRICS

if TYPE_CHECKING:
    from collections.abc import Mapping

FONTS = b"""/Font <<
    /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>
    /F2 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>
    /F3 << /Type /Font /Subtype /Type1 /BaseFont /%b /FirstChar 65 /LastChar 80
        /Widths [600 600 600 600 600 600 600 600 600 600 600 600 600 600 600 600]
        /FontDescriptor << /Type /FontDescriptor /FontName /%b /FontBBox [0 -200 600 2100] >> >>
>>"""
LIGHT = "Helvetica"
BOLD = "Helvetica-Bold"
SYMBOLS = "symbols"
FONT_NAMES = MappingProxyType({LIGHT: b"/F1", BOLD: b"/F2", SYMBOLS: b"/F3"})
# From the baseline of a text to its top, as a part of the size.
ASCENT = 0.793
# From one line to the next one, in names and terms and in tables.
LINE = 10.8
ROW = 9.9
LEFT = 49.5
VALUE_LEFT = 201.3
RIGHT_PART = 362.7


class Style(NamedTuple):
    """The letters of a text."""

    size: float
    font: str = LIGHT


LARGE = Style(12)
TERM = Style(9)
TERM_LABEL = Style(9, BOLD)
CELL = Style(7)
CELL_LABEL = Style(7, BOLD)
TINY = Style(6)
QR_CODE = Style(2.5, SYMBOLS)


class Stray(NamedTuple):
    """A text at any place."""

    page: int
    left: float
    top: float
    text: str
    style: Style = CELL


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeBill:
    """What a document shows. An empty text is not drawn."""

    # Other words for the labels, but not for their English half.
    labels: Mapping[str, str] = field(default_factory=dict)
    title: str = "Bill / Invoice"
    copy_note: str = "Original invoice, copy 1 (1/1)"
    seller: Lines = (
        "Lantern Signals Test Ltd.",
        "00073 Pretend Harbour, 7 Invented Quay",
        "Tax administration number: 00000073-0-00",
        "Bank account: 00000000-00000073-00000000",
        "www.lantern.example - Customer service: 0073",
    )
    brand: str = "Lantern"
    payer: Lines = ("Sample Placeholder", "Pretend Springs", "19 Invented Road", "00619")
    buyer: Lines = ("Sample Placeholder", "00619 Pretend Springs", "19 Invented Road")
    period: str = "2031.02.01. - 2031.02.28."
    issued: str = "2031.03.06."
    due: str = "2031.03.27."
    supplied: str = "2031.03.25."
    method: str = "bank transfer"
    number: str = "LS-3102-731"
    customer: str = "731731"
    billing_id: str = "9000731"
    symbol: str = "Ft"
    notes: Lines = (
        "Your tax number: 00000619-0-00",
        "Your ID for direct debit: 0900073100. All lanterns of this document are invented,",
        "and nobody has to light one.",
    )
    qr_code: Lines = ()
    caption: Lines = ("Scan this QR", "code to pay by", "bank card", "online!")
    mark: Lines = ("Lit with", "care")
    signature: str = "Printed in the harbour office."
    program: str = "Lantern Ledger"
    page_number: str = "{page}/{count}"
    intro: str = "A lantern needs oil and a flame."
    phones: tuple[MadePhone, ...] = PHONES
    notice: str = "The harbour is open every day."
    # The number, the day and the amount. An empty number leaves out the label too.
    previous: Lines = ("LS-3101-690", "2031.02.05.", "3270,00")
    payments: tuple[Lines, ...] = (("Payment", "2031.02.19.", "-3000,00"),)
    until: str = "2031.03.05."
    # Each replaces a drawn text by another one, at all places or only at one, counted from 0.
    edits: tuple[tuple[str, str] | tuple[str, str, int], ...] = ()
    # Text at any place.
    extra: tuple[Stray, ...] = ()
    # A page, and the edges between which nothing is drawn on it.
    missing: tuple[int, float, float] = (0, 0, 0)
    # Whether the file has the last text of a page first.
    is_reversed: bool = False
    symbol_font: str = "DDBarcode"
    # Whether the labels have the same letters as the items.
    has_one_font: bool = False


# The large square in a corner of a QR code of 45 modules.
SQUARE = ("#######", "#.....#", "#.###.#", "#.###.#", "#.###.#", "#.....#", "#######")
# What a letter shows from top to bottom: "A" is all dark, and "P" all light.
MODULES = str.maketrans("#.", "01")


def make_qr_code() -> Lines:
    """Draws the three large squares of a QR code with letters, and stripes between them."""
    top = (square + "." * 31 + square for square in SQUARE)
    middle = repeat("#." * 22 + "#", 31)
    bottom = (square + "." * 38 for square in SQUARE)
    # The last line of letters has three rows more than the code.
    light = repeat("." * 45, 3)
    rows = chain(top, middle, bottom, light)
    return tuple(map(_draw_letters, batched(rows, 4, strict=True)))


def _draw_letters(rows: Lines) -> str:
    columns = map("".join, zip(*rows, strict=True))
    numbers = (int(column.translate(MODULES), 2) for column in columns)
    return "".join("ABCDEFGHIJKLMNOP"[number] for number in numbers)


def choose_font(bill: MadeBill, style: Style) -> str:
    """Returns the font of a style in this document."""
    return LIGHT if bill.has_one_font and style.font == BOLD else style.font


class Pages:
    """The drawings of the pages, text by text, and the top of the next row."""

    def __init__(self, bill: MadeBill) -> None:
        """Starts the first page."""
        self.bill = bill
        self.drawings: list[list[bytes]] = [[]]
        self.top: float = 0
        self._counts: Counter[str] = Counter()

    def write(self, left: float, top: float, text: str, style: Style = CELL) -> None:
        """Writes a text, if there is one, with the edits of the document."""
        printed = self._edit(text)
        self._counts[text] += 1
        page, start, end = self.bill.missing
        is_missing = page == len(self.drawings) and start <= top < end
        if printed and not is_missing:
            baseline = top + ASCENT * style.size
            drawing = draw_text(left, baseline, printed, style.size)
            font = FONT_NAMES[choose_font(self.bill, style)]
            named = drawing.replace(b"/F1", font, 1)
            self.drawings[-1].append(named)

    def write_right(self, right: float, top: float, text: str, style: Style = CELL) -> None:
        """Writes a text that ends at a place."""
        widths = FONT_METRICS[choose_font(self.bill, style)][1]
        # The metrics do not have the sign of the euro, so the parser takes it as one without a width.
        printed = self._edit(text)
        width = sum(widths.get(letter, 0) for letter in printed)
        left = right - width / 1000 * style.size
        self.write(left, top, text, style)

    def write_lines(self, left: float, top: float, lines: Lines, style: Style = TERM) -> None:
        """Writes lines at the usual distance."""
        for place, line in enumerate(lines):
            self.write(left, top + LINE * place, line, style)

    def label(self, left: float, label: str, style: Style = CELL_LABEL, behind: str = "") -> None:
        """Writes a label at the top of the row. The text behind it belongs to the same line."""
        text = self.translate(label) + behind
        self.write(left, self.top, text, style)

    def label_line(self, left: float, top: float, label: str) -> None:
        """Writes a label with its English half, which stays the same."""
        first, slash, english = label.partition("/")
        text = self.translate(first) + slash + english
        self.write(left, top, text, TERM)

    def row(self, texts: Lines, rights: tuple[float, ...], style: Style = CELL) -> None:
        """Writes the numbers of a row."""
        for text, right in zip(texts, rights, strict=True):
            self.write_right(right, self.top, text, style)

    def translate(self, label: str) -> str:
        """Returns the wording of a label in the language of the document."""
        return self.bill.labels.get(label, label)

    def translate_start(self, line: str) -> str:
        """Translates the label in front of a colon, which can stand behind a hyphen."""
        start, dash, end = line.rpartition(" - ")
        label, colon, text = end.partition(":")
        if not colon:
            return line
        return "".join((start, dash, self.translate(label), colon, text))

    def _edit(self, text: str) -> str:
        place = self._counts[text]
        for old, new, *places in self.bill.edits:
            if old == text and place in (places or [place]):
                return new
        return text
