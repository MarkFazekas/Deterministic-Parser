"""Makes invoices with the layout Exotic India, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The lines of a name, an amount, and the small lines, the last of which has the quantity.
MadeItem = tuple[Lines, str, Lines]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 95.5
MIDDLE = 298
RIGHT = 500.5
TITLE = 18
ROW = 10.5
USUAL = 9.75
SMALL = 9
PAGE_BREAK = "\f"
# The top of a text is this part of its size above its baseline.
ABOVE = 0.93
# The tops of the first line of a page: that of a row, of the labels of the addresses, and of a text that goes on.
ROW_TOP = 44.2
LABELS_TOP = 48.7
TEXT_TOP = 28.5


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeOrder:
    """What an invoice shows. A page break is the start of a line, of an amount's label or of the first address label.

    An empty greeting, day, heading or address leaves its space empty.
    """

    title: str = "Invoice"
    greeting: Lines = ("Hey Sam Placeholder,",)
    message: Lines = ("We've got your order! Your world is about to look a whole lot better.",)
    number: Lines = ("INVOICE NO. T-501",)
    day: str = "Aug 3, 2031"
    heading: str = "ITEMS ORDERED"
    items: tuple[MadeItem, ...] = (
        (("ZZ1: Pottery tile",), "EUR 40.00", ("Clay", "By hand", "Quantity: 2")),
        (("ZZ2: Brush",), "EUR 6.50", ("Quantity: 1",)),
    )
    totals: tuple[tuple[str, str], ...] = (
        ("Adjustments (Coupon)", "(-)EUR 1.50"),
        ("Order Total", "EUR 45"),
    )
    labels: tuple[str, str] = ("EXPORTER ADDRESS", "BILLING ADDRESS")
    exporter: Lines = ("Maple Test Goods", "8 Invented Lane", "Placeholder Town")
    billing: Lines = ("Sam Placeholder", "31 Pretend Road")
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far, and the top of the last line."""

    def __init__(self) -> None:
        self.drawings = [b""]
        self.top: float = 0

    def write(self, left: float, text: str, size: float) -> None:
        self.write_at(-1, (left, self.top, text, size))

    def write_at(self, page: int, extra: ExtraText) -> None:
        left, top, text, size = extra
        baseline = top + ABOVE * size
        self.drawings[page] += draw_text(left, baseline, text, size)

    def write_up_to(self, right: float, text: str, size: float) -> None:
        self.write(right - measure(text, size), text, size)

    def write_centered(self, text: str, size: float) -> None:
        width = measure(text, size)
        self.write(MIDDLE - width / 2, text, size)

    def go_on(self, text: str, distance: float, top: float = TEXT_TOP) -> str:
        """Goes down, or to the next page if the text starts with a page break, and returns the text without it."""
        if text.startswith(PAGE_BREAK):
            self.drawings.append(b"")
            self.top = top
        else:
            self.top += distance
        return text.removeprefix(PAGE_BREAK)


def make_order(order: MadeOrder, scale: bytes = b"") -> bytes:
    """Draws an invoice; `scale` is an operator that changes its size and its place."""
    pages = _Pages()
    _write_top(pages, order)
    _write_items(pages, order)
    _write_addresses(pages, order)
    for extra in order.extra:
        pages.write_at(0, extra)
    for late in order.late_extra:
        pages.write_at(-1, late)
    return make_pdf(*(scale + drawing for drawing in pages.drawings))


def _write_top(pages: _Pages, order: MadeOrder) -> None:
    pages.top = 135
    pages.write_centered(order.title, TITLE)
    pages.top = 183 - 15
    for line in order.greeting:
        pages.top += 15
        pages.write_centered(line, USUAL)
    pages.top = max(pages.top, 183) + 10.5
    for line in order.message:
        pages.top += 15
        pages.write_centered(line, USUAL)
    pages.top += 51.75 - 14.25
    for line in order.number:
        pages.top += 14.25
        pages.write_centered(line, ROW)
    pages.top += 14.25
    pages.write_centered(order.day, USUAL)
    pages.top += 51.75
    pages.write(LEFT, order.heading, USUAL)


def _write_items(pages: _Pages, order: MadeOrder) -> None:
    distance: float = 39
    for (first, *names), amount, details in order.items:
        _write_row(pages, first, amount, distance)
        distance = 51
        for name in names:
            pages.write(LEFT, pages.go_on(name, 15), ROW)
        # The small lines are nearer to each other than to the name.
        gap = 18
        for line in details:
            pages.write(LEFT, pages.go_on(line, gap), SMALL)
            gap = 12
    for label, total in order.totals:
        _write_row(pages, label, total, distance)
        distance = 22.5


def _write_row(pages: _Pages, name: str, amount: str, distance: float) -> None:
    pages.write(LEFT, pages.go_on(name, distance, ROW_TOP), ROW)
    pages.write_up_to(RIGHT, amount, ROW)


def _write_addresses(pages: _Pages, order: MadeOrder) -> None:
    exporter, billing = order.labels
    pages.write(LEFT, pages.go_on(exporter, 68.25, LABELS_TOP), USUAL)
    pages.write_up_to(RIGHT, billing, USUAL)
    # The addresses stand side by side, and the left one never goes on on the next page.
    start = pages.top
    pages.top += 7.5
    for line in order.exporter:
        pages.top += 15
        pages.write(LEFT, line, USUAL)
    pages.top = start + 7.5
    for text in order.billing:
        pages.write_up_to(RIGHT, pages.go_on(text, 15), USUAL)
