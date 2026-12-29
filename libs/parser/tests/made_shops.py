"""Makes invoices with the layout WooCommerce, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_carts import draw_top
from made_pdfs import make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The left edge, the top, the text and its size.
ExtraText = tuple[float, float, str, float]
# The label and the lines of the value.
Detail = tuple[str, Lines]

LEFT = 60.1
QUANTITY = 349.2
PRICE = 445.6
MIDDLE = 297.6
SIZE = 9
LINE = 13.5
# The last place at which a row, the totals or the footer still fits on a page.
LAST_ROW = 790
LAST_TOTAL = 800
LAST_FOOTER = 813.5
# Where the footer stands on the first page if it has up to four lines.
FOOTER = 761.1


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeItem:
    """A row of the table."""

    names: Lines
    quantity: str
    amount: str


@dataclass(frozen=True, slots=True, kw_only=True)
class MadeShop:
    """What an invoice shows."""

    seller: Lines = ("Maple Test Pottery", "8 Invented Lane", "Placeholder Town")
    logo_height: float = 0
    title: str = "INVOICE"
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Tax Number: EX000000031", "Testland", "sam@hut.example")
    details: tuple[Detail, ...] = (
        ("Invoice Number:", ("MT70031",)),
        ("Invoice Date:", ("May 3, 2031",)),
        ("Order Number:", ("7031",)),
        ("Order Date:", ("May 2, 2031",)),
        ("Payment Method:", ("Bank transfer",)),
    )
    headers: Lines = ("Product", "Quantity", "Price")
    items: tuple[MadeItem, ...] = (
        MadeItem(names=("Clay Jug",), quantity="2", amount="80.50 \N{EURO SIGN}"),
        MadeItem(names=("Clay Cup",), quantity="1", amount="1210.00 \N{EURO SIGN}"),
    )
    totals: tuple[tuple[str, str], ...] = (
        ("Subtotal", "1290.50 \N{EURO SIGN}"),
        ("Total", "1290.50 \N{EURO SIGN}"),
    )
    # Whether the footer is on a page of its own, also if it had space on the one before.
    has_footer_page: bool = False
    footer: Lines = ("Good to know", "The shop is closed in May.")
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far. Places are the tops of the texts."""

    def __init__(self) -> None:
        self.drawings = [b""]

    def write(self, left: float, top: float, text: str, size: float = SIZE) -> None:
        self.drawings[-1] += draw_top(left, top, text, size)

    def write_block(self, left: float, top: float, lines: Lines) -> float:
        """Returns the top of the last line."""
        for index, line in enumerate(lines):
            self.write(left, top + index * LINE, line)
        return top + LINE * (len(lines) - 1)


def make_shop(shop: MadeShop) -> bytes:
    """Draws an invoice, with a new page where the next part has no space."""
    pages = _Pages()
    header = _write_top(pages, shop)
    last = _write_items(pages, shop, header)
    last = _write_totals(pages, shop, last)
    _write_footer(pages, shop, last)
    for text in shop.extra:
        pages.drawings[0] += draw_top(*text)
    for text in shop.late_extra:
        pages.write(*text)
    return make_pdf(*pages.drawings)


def _write_top(pages: _Pages, shop: MadeShop) -> float:
    """Returns the top of the header of the table."""
    title = 63.7
    if shop.seller:
        title = pages.write_block(346.6, 33.4, shop.seller) + 44.5
    title += shop.logo_height
    pages.write(56.7, title, shop.title, 16)
    header = title + 67.2
    if shop.buyer or shop.details:
        header = title
    if shop.buyer:
        header = pages.write_block(57.4, title + 33.4, shop.buyer) + 47
    place = title + 34.2
    for label, lines in shop.details:
        pages.write(347.3, place, label)
        last = pages.write_block(443, place, lines)
        header = max(header, last + 47.2)
        place = last + 15
    return header


def _write_header(pages: _Pages, shop: MadeShop, top: float) -> None:
    columns = zip((LEFT, QUANTITY, PRICE), shop.headers, strict=True)
    for left, text in columns:
        pages.write(left, top, text)


def _write_items(pages: _Pages, shop: MadeShop, header: float) -> float:
    """Returns the place of the subtotal."""
    _write_header(pages, shop, header)
    place = header + 21
    for item in shop.items:
        height = LINE * (len(item.names) - 1)
        if place + height > LAST_ROW:
            pages.drawings.append(b"")
            _write_header(pages, shop, 37.1)
            place = 58.1
        last = pages.write_block(LEFT, place, item.names)
        if item.quantity:
            pages.write(QUANTITY, place, item.quantity)
        if item.amount:
            pages.write(PRICE, place, item.amount)
        place = last + 27
    if shop.items:
        return place + 15
    # A browser rounds the place of the table, which the columns above it move.
    has_columns = shop.buyer or shop.details
    return header + 36 if has_columns else header + 35.2


def _write_totals(pages: _Pages, shop: MadeShop, top: float) -> float:
    """Returns the top of the last row."""
    height = 21.7 * (len(shop.totals) - 1)
    if top + height > LAST_TOTAL:
        pages.drawings.append(b"")
        top = 37.1
    for index, (label, amount) in enumerate(shop.totals):
        pages.write(QUANTITY - 0.2, top + index * 21.7, label)
        pages.write(PRICE, top + index * 21.7, amount)
    return top + height


def _write_footer(pages: _Pages, shop: MadeShop, last: float) -> None:
    height = LINE * (len(shop.footer) - 1)
    place = last + 38.2
    if len(pages.drawings) == 1:
        place = max(place, min(FOOTER, LAST_FOOTER - height))
    if shop.has_footer_page or place + height > LAST_FOOTER + 1:
        pages.drawings.append(b"")
        place = 38.6
    for index, line in enumerate(shop.footer):
        left = MIDDLE - measure(line, SIZE) / 2
        pages.write(left, place + index * LINE, line)
