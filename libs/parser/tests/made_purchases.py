"""Makes receipts with the layout Purchase Confirmed, so that a test can change one thing in them."""

from dataclasses import dataclass

from made_pdfs import PAGE_HEIGHT, draw_text, make_pdf
from made_statements import measure

Lines = tuple[str, ...]
# The lines of a label and those of its amount.
MadeRow = tuple[Lines, Lines]
# The left edge, the baseline, the text and its size.
ExtraText = tuple[float, float, str, float]

LEFT = 71.25
RIGHT = 525
WIDTH = RIGHT - LEFT
COLUMN = WIDTH / 5
SELLER = LEFT + 45
PRODUCT = LEFT + 0.15 * WIDTH
TOTALS = 293.25
PAID_RIGHT = 499.6
TITLE = 21
TOTAL = 18
USUAL = 12
SMALL = 10.5
# The top of a text is this part of its size above its baseline.
ASCENT = 0.793
PAGE_BREAK = "\f"
# The first line of a page with text of the details, and the top of a row with the product.
DETAILS_TOP = 47.98
ROW_TOP = 71.54
LOGO_HEIGHT = 36


@dataclass(frozen=True, slots=True, kw_only=True)
class MadePurchase:
    """What a receipt shows. A page break is a line of the buyer, or the start of the product or of a row's label."""

    seller: Lines = ("Maple Test Lessons", "hello@maple.example")
    address: Lines = ("Maple Test Ltd", "8 Invented Lane", "Placeholder Town", "Tax #: QQ000077")
    title: str = "Your purchase is confirmed"
    amount_label: str = "Amount paid"
    paid: Lines = ("$79.20 USD",)
    # The labels of the columns, and the lines below them.
    labels: Lines = ("Purchased By", "Date", "Invoice #", "Transaction no.", "Payment method")
    buyer: Lines = ("Sam Placeholder", "31 Pretend Road", "Nowhere")
    day: Lines = ("May 3, 2031",)
    number: Lines = ("T-501",)
    transaction: Lines = ("TX00000TEST9",)
    payment: Lines = ("PayPal",)
    # Where the last column starts, as a part of the width.
    payment_column: float = 0.8
    # Where the payment method starts, from the left edge of its column.
    payment_move: float = 1.5
    # From the labels to the first line, and from line to line.
    distances: tuple[float, float] = (13.5, 12)
    product: Lines = ("Pottery lessons with", "a test wheel")
    price: Lines = ("$90.00",)
    # Rows with more products, and the space above each of them.
    other_products: tuple[MadeRow, ...] = ()
    product_space: float = 0
    # Space that a high picture of the product adds above and below it.
    picture_space: float = 0
    rows: tuple[MadeRow, ...] = (
        (("Subtotal",), ("$90.00",)),
        (("Coupon: TEST-FIVE", "(20% off once)"), ("-$18.00",)),
        (("Sales tax (10%)",), ("$7.20",)),
    )
    total: MadeRow = (("Total paid",), ("$79.20",))
    # How large the browser prints the page.
    scale: float = 1
    # Text at any place of the first page and of the last one.
    extra: tuple[ExtraText, ...] = ()
    late_extra: tuple[ExtraText, ...] = ()


class _Pages:
    """The drawings of the pages so far. Places are the tops of the texts."""

    def __init__(self) -> None:
        self.drawings = [b""]

    def write(self, left: float, top: float, text: str, size: float) -> None:
        baseline = top + ASCENT * size
        self.drawings[-1] += draw_text(left, baseline, text, size)

    def write_lines(self, left: float, top: float, lines: Lines, size: float, distance: float) -> None:
        for index, line in enumerate(lines):
            self.write(left, top + index * distance, line, size)

    def write_amount(self, top: float, lines: Lines, size: float, distance: float, right: float = RIGHT) -> None:
        """Writes lines that end at an edge."""
        for index, line in enumerate(lines):
            left = right - measure(line, size)
            self.write(left, top + index * distance, line, size)

    def write_extra(self, page: int, extra: tuple[ExtraText, ...]) -> None:
        for text in extra:
            self.drawings[page] += draw_text(*text)

    def start_part(self, lines: Lines, top: float) -> tuple[Lines, float]:
        """Goes to the next page if the lines start with a page break, and returns the lines and their place."""
        first = "".join(lines[:1])
        if not first.startswith(PAGE_BREAK):
            return lines, top
        self.drawings.append(b"")
        return (first.removeprefix(PAGE_BREAK), *lines[1:]), ROW_TOP


def make_purchase(purchase: MadePurchase) -> bytes:
    """Draws a receipt."""
    pages = _Pages()
    place = _write_header(pages, purchase)
    place = _write_paid(pages, purchase, place)
    place = _write_details(pages, purchase, place)
    place = _write_product(pages, purchase, place)
    _write_totals(pages, purchase, place)
    pages.write_extra(0, purchase.extra)
    pages.write_extra(-1, purchase.late_extra)
    scale = purchase.scale
    # The top left corner of the page stays where it is.
    matrix = b"%g 0 0 %g 0 %g cm " % (scale, scale, PAGE_HEIGHT * (1 - scale))
    return make_pdf(*(matrix + drawing for drawing in pages.drawings))


def _write_header(pages: _Pages, purchase: MadePurchase) -> float:
    """Returns the top of the label of the paid amount."""
    top = 49.48
    seller_height = 15 * len(purchase.seller)
    seller_top = top + max(LOGO_HEIGHT - seller_height, 0) / 2
    pages.write_lines(SELLER, seller_top, purchase.seller, SMALL, 15)
    pages.write_amount(top, purchase.address, SMALL, 15)
    address_height = 15 * len(purchase.address)
    return top + max(seller_height, address_height, LOGO_HEIGHT) + 36.75


def _write_paid(pages: _Pages, purchase: MadePurchase, top: float) -> float:
    """Returns the top of the last line of the paid amount."""
    pages.write(425, top, purchase.amount_label, SMALL)
    first = top + 20.22
    height = 22.5 * (len(purchase.paid) - 1)
    middle = first + height / 2
    pages.write(LEFT, middle - 10.5, purchase.title, TITLE)
    pages.write_amount(first, purchase.paid, TITLE, 22.5, PAID_RIGHT)
    return first + height


def _write_details(pages: _Pages, purchase: MadePurchase, top: float) -> float:
    """Returns the top of the row with the product."""
    if not any(purchase.labels):
        return top + 115.84
    start, distance = purchase.distances
    labels_top = top + 60.78
    first = labels_top + start
    _write_labels(pages, purchase, labels_top)
    columns = (purchase.day, purchase.number, purchase.transaction)
    for number, lines in enumerate(columns, start=1):
        pages.write_lines(LEFT + number * COLUMN, first, lines, SMALL, distance)
    _write_payment(pages, purchase, first)
    return _write_buyer(pages, purchase, first) + 62.56 + distance / 2


def _write_labels(pages: _Pages, purchase: MadePurchase, top: float) -> None:
    *others, payment = purchase.labels
    for index, label in enumerate(others):
        pages.write(LEFT + index * COLUMN, top, label, SMALL)
    pages.write(LEFT + purchase.payment_column * WIDTH, top, payment, SMALL)


def _write_payment(pages: _Pages, purchase: MadePurchase, first: float) -> None:
    _, distance = purchase.distances
    move = purchase.payment_move
    left = LEFT + purchase.payment_column * WIDTH + move
    # It is moved down too, but not as far as behind the picture of a card.
    top = first + min(move, 1.5)
    pages.write_lines(left, top, purchase.payment, SMALL, distance)


def _write_buyer(pages: _Pages, purchase: MadePurchase, first: float) -> float:
    """Returns the top of the last line of all columns."""
    _, distance = purchase.distances
    others = (purchase.day, purchase.number, purchase.transaction, purchase.payment)
    line_count = max(map(len, others))
    last = first + distance * (line_count - 1)
    place = first
    for line in purchase.buyer:
        if line == PAGE_BREAK:
            pages.drawings.append(b"")
            place = DETAILS_TOP + (distance - 12) / 2
            last = place
            continue
        pages.write(LEFT, place, line, SMALL)
        last = max(last, place)
        place += distance
    return last


def _write_product(pages: _Pages, purchase: MadePurchase, top: float) -> float:
    """Returns the top of the subtotal."""
    lines, top = pages.start_part(purchase.product, top)
    product_height = 18 * len(lines)
    price_height = 18 * len(purchase.price)
    height = max(product_height, price_height, 30) + 2 * purchase.picture_space
    product_top = top + (height - product_height) / 2
    price_top = top + (height - price_height) / 2
    pages.write_lines(PRODUCT, product_top, lines, USUAL, 18)
    pages.write_amount(price_top, purchase.price, USUAL, 18)
    end = top + height
    for name, price in purchase.other_products:
        end += purchase.product_space
        pages.write_lines(PRODUCT, end + 6, name, USUAL, 18)
        pages.write_amount(end + 6, price, USUAL, 18)
        end += 30
    return end + 42.75


def _write_totals(pages: _Pages, purchase: MadePurchase, top: float) -> None:
    for row in purchase.rows:
        top = _write_row(pages, row, top, USUAL) + 33
    _write_row(pages, purchase.total, top + 16.27, TOTAL)


def _write_row(pages: _Pages, row: MadeRow, top: float, size: float) -> float:
    """Returns the top of the last line."""
    label, amount = row
    distance = 1.5 * size
    label, top = pages.start_part(label, top)
    pages.write_lines(TOTALS, top, label, size, distance)
    pages.write_amount(top, amount, size, distance)
    line_count = max(len(label), len(amount))
    return top + distance * (line_count - 1)
