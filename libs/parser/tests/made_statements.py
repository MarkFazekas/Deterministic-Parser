"""Makes statements with the layout Card Payment, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import draw_text, make_pdf, move_down
from pdfminer.fontmetrics import FONT_METRICS

Lines = tuple[str, ...]
# A label and its lines; one line stands beside the label.
Row = tuple[str, Lines]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

RIGHT = 555.7
LEFT = 39.7
QR_WIDTH = 36.8
CONTACTS_WIDTH = 102.7
USUAL = 8.25
LARGE = 12.38
SMALL = 6.19
TINY = 4.5
PAGE_BREAK = "\f"
# The lowest baseline above the last line of a page.
END = 786

LEGAL_TEXT = ("Brightwater Test is an invented bank.", "It keeps no money.", "", "Its rules are made up.")


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeStatement:
    """What a statement shows. A page break is a line of its own."""

    title: str = "EUR Statement"
    generated: str = "Generated on Mar 9, 2031"
    bank: Lines = ("Brightwater Test",)
    holder: Lines = ("Sam Placeholder",)
    address: Lines = ("7 Fictional Road", "Sample City")
    account: tuple[Row, ...] = (
        ("IBAN", ("QQ94TEST00000000000042",)),
        ("BIC", ("TEST0000",)),
        ("Account Number", ("000000042",)),
    )
    heading: str = "Transaction"
    header: Lines = ("Value date", "Description", "Money out")
    day: str = "Mar 5, 2031"
    description: Lines = ("Corner Shop",)
    amount: str = "42.10 EUR"
    details: Lines = ("To: CORNER SHOP, Sample City, GBR", "Card: 400000******0010", "Authorization code: Z9Y8X7")
    has_qr: bool = False
    contacts: tuple[tuple[str, float], ...] = (("Call us", USUAL), ("+00 555 0199", SMALL))
    # An empty line separates two paragraphs.
    legal_text: Lines = LEGAL_TEXT
    copyright_line: str = "(c) 2031 Brightwater Test"
    page_number: str = "Page {page} of {count}"
    # Text at any place of the first page.
    extra: tuple[ExtraText, ...] = ()
    # Text at any place of the last page.
    late_extra: tuple[ExtraText, ...] = ()
    # The space that is left at the end of the first page where a text goes on at the second one, in points.
    room: float = 0


class _Pages:
    """The drawings of the pages so far, and the place of the next line."""

    def __init__(self, end: float = END) -> None:
        self.drawings = [b""]
        self._end = end
        self.baseline: float = 0

    def write(self, left: float, baseline: float, text: str, size: float = USUAL) -> None:
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, baseline: float, text: str, size: float = USUAL) -> None:
        self.write(right - measure(text, size), baseline, text, size)

    def write_lines(self, left: float, lines: Lines, size: float, distance: float) -> None:
        """Writes lines from the current place on."""
        for line in lines:
            if line == PAGE_BREAK:
                self._start_page(self.baseline - distance)
            else:
                self.write(left, self.baseline, line, size)
                self.baseline += distance

    def _start_page(self, last_baseline: float) -> None:
        """Starts a page. The last line above it is at the end of its page, if that is the first one."""
        if len(self.drawings) == 1:
            distance = self._end - last_baseline
            self.drawings[0] = move_down(self.drawings[0], distance)
        self.drawings.append(b"")
        self.baseline = 60


def measure(text: str, size: float) -> float:
    """Measures the width of a text."""
    widths = FONT_METRICS["Helvetica"][1]
    letters = [widths[letter] for letter in text]
    return sum(letters) * size / 1000


def make_statement(statement: MadeStatement, page: bytes = b"") -> bytes:
    """Draws a statement; `page` adds entries to each page."""
    pages = _Pages(END - statement.room)
    for extra in statement.extra:
        pages.write(*extra)
    _write_top(pages, statement)
    _write_table(pages, statement)
    _write_closing(pages, statement)
    for late_extra in statement.late_extra:
        pages.write(*late_extra)
    count = len(pages.drawings)
    for index in range(count):
        number = statement.page_number.format(page=index + 1, count=count)
        last = _Pages()
        last.write(LEFT, 802.5, statement.copyright_line)
        last.write_up_to(RIGHT, 802.5, number)
        pages.drawings[index] += last.drawings[0]
    return make_pdf(*pages.drawings, page=page)


def _write_top(pages: _Pages, statement: MadeStatement) -> None:
    pages.write_up_to(RIGHT, 91.5, statement.title, 20.6)
    pages.write_up_to(RIGHT, 104.3, statement.generated)
    pages.baseline = 98.2
    pages.write_lines(LEFT, statement.bank, LARGE, 18.7)
    baseline = 146.2
    for label, numbers in statement.account:
        # The number of the account stands a little apart.
        baseline += 10 if label == "Account Number" and baseline > 150 else 0
        pages.write(353.1, baseline, label)
        for number in numbers:
            pages.write(419.5, baseline, number)
            baseline += 12.4
    pages.baseline = 153
    pages.write_lines(LEFT, statement.holder, LARGE, 18.7)
    pages.baseline += 4.3
    pages.write_lines(LEFT, statement.address, USUAL, 12.4)


def _write_table(pages: _Pages, statement: MadeStatement) -> None:
    pages.baseline = max(pages.baseline, 200) + 29
    pages.write(LEFT, pages.baseline, statement.heading, LARGE)
    pages.baseline += 26
    day, description, amount = statement.header
    pages.write(42.7, pages.baseline, day)
    pages.write(155.1, pages.baseline, description)
    pages.write_up_to(RIGHT, pages.baseline, amount)
    pages.baseline += 19
    pages.write(42.7, pages.baseline, statement.day)
    pages.write_up_to(RIGHT, pages.baseline, statement.amount)
    pages.write_lines(155.1, statement.description, USUAL, 12.4)
    pages.baseline -= 5
    pages.write_lines(155.1, statement.details, TINY, 5.25)


def _write_closing(pages: _Pages, statement: MadeStatement) -> None:
    """Writes the contacts beside the legal text. The block ends at the bottom of the first page."""
    left = LEFT + QR_WIDTH if statement.has_qr else LEFT
    legal_left = left + CONTACTS_WIDTH if statement.contacts else left
    text = statement.legal_text
    line_count = text.index(PAGE_BREAK) if PAGE_BREAK in text else len(text)
    start = 789 - 6.2 * (line_count - 1)
    if statement.contacts:
        height = 9.5 * (len(statement.contacts) - 1)
        start = min(start, 787 - height)
        for row, (contact, size) in enumerate(statement.contacts):
            pages.write(left, start + 9.5 * row, contact, size)
    pages.baseline = start - 1 if statement.contacts else start
    pages.write_lines(legal_left, text, SMALL, 6.2)
