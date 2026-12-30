"""Makes phone bills with the layout Yettel, so that a test can change one thing in them.

The amounts follow from the items. An edit replaces a drawn text, so that a test can also print something that does not
follow.
"""

from decimal import ROUND_HALF_UP, Decimal

from made_pdfs import make_pdf
from made_yettel_amounts import ZERO, Amounts, add_up, grouped
from made_yettel_appendix import write_appendix
from made_yettel_pages import (
    CELL,
    FONTS,
    LARGE,
    LEFT,
    LINE,
    QR_CODE,
    RIGHT_PART,
    TERM,
    TERM_LABEL,
    TINY,
    VALUE_LEFT,
    MadeBill,
    Pages,
    Style,
)

TERMS_TOP = 192.4
CODES_TOP = 214
CODES_LEFT = 493.2
FIRST_RIGHTS = (308.9, 390.8, 472.7)
HEADER_RIGHTS = (311.8, 393.9, 475.2)
INDENTED = 73.8
INDENTED_LABELS = ("Fees of telecom services", "No item changes the amount to pay")
PAYER = Style(10)
# From one line to the next one in the code and in the mark.
NARROW = 5.76
# The left edge and the top of the page number on the first page and on the others.
FIRST_NUMBER = (481.8, 526)
OTHER_NUMBER = (476.6, 816)


def make_bill(bill: MadeBill, *order: int) -> bytes:
    """Draws a document, or only some of its pages, by their numbers from 1 on."""
    pages = Pages(bill)
    _write_parties(pages)
    _write_terms(pages)
    _write_codes(pages)
    _write_amounts(pages)
    _write_notes(pages)
    write_appendix(pages, get_payable(bill))
    drawings = _finish(pages)
    chosen = [drawings[number - 1] for number in order]
    name = bill.symbol_font.encode()
    return make_pdf(*(chosen or drawings), resources=FONTS % (name, name))


def get_payable(bill: MadeBill) -> Amounts:
    """Rounds the two parts of the amount to pay, each for itself."""
    fees = add_up(phone.fees for phone in bill.phones)
    if bill.symbol != "Ft":
        return fees
    net = fees.net.quantize(Decimal(1), ROUND_HALF_UP)
    vat = fees.vat.quantize(Decimal(1), ROUND_HALF_UP)
    return Amounts(net, vat, net + vat)


def _write_parties(pages: Pages) -> None:
    bill = pages.bill
    pages.write(192.9, 17.8, bill.title, LARGE)
    pages.write(192.9, 41.6, bill.copy_note, TERM)
    seller = map(pages.translate_start, bill.seller)
    pages.write_lines(RIGHT_PART, 20.1, tuple(seller))
    pages.label_line(RIGHT_PART, 84.7, "Invoice payer/Bill payer")
    pages.label_line(LEFT, 106.3, "Buyer name, address/Customer name, address")
    pages.write_lines(374.1, 116.3, bill.payer, PAYER)
    pages.write_lines(LEFT, 117.1, bill.buyer)


def _write_terms(pages: Pages) -> None:
    bill = pages.bill
    terms = {
        "Invoiced period/Billing period": bill.period,
        "Date of bill/Invoice date": bill.issued,
        "Pay no later than/Payment due date": bill.due,
        "Day of supply/Fulfillment date": bill.supplied,
        "Way to pay/Method of payment": bill.method,
    }
    for place, label in enumerate(terms):
        pages.label_line(LEFT, TERMS_TOP + LINE * place, label)
    # An empty text is not drawn.
    pages.write_lines(VALUE_LEFT, TERMS_TOP, tuple(terms.values()))


def _write_codes(pages: Pages) -> None:
    bill = pages.bill
    word = pages.translate("number")
    customer = f"{bill.brand} {word}/{bill.brand} ID"
    pages.label_line(RIGHT_PART, CODES_TOP, "Bill number/Invoice number")
    pages.label_line(RIGHT_PART, CODES_TOP + LINE, customer)
    pages.label_line(RIGHT_PART, CODES_TOP + 2 * LINE, "Invoicing number/Billing ID")
    pages.write_lines(CODES_LEFT, CODES_TOP, (bill.number, bill.customer, bill.billing_id))


def _write_amounts(pages: Pages) -> None:
    bill = pages.bill
    payable = get_payable(bill)
    pages.top = 259.2
    pages.label(LEFT, "To pay", LARGE)
    amount = f"{grouped(payable.gross)} {bill.symbol}"
    pages.write_right(474.9, pages.top, amount, LARGE)
    pages.top = 289.4
    pages.label(LEFT, "Fees of the period", TERM_LABEL)
    labels = [pages.translate(label) for label in ("Net amount", "VAT amount", "Total")]
    printed = [f"{label} {bill.symbol}" for label in labels]
    pages.row(tuple(printed), HEADER_RIGHTS, TERM_LABEL)
    _write_rows(pages, payable)


def _write_rows(pages: Pages, payable: Amounts) -> None:
    phones = pages.bill.phones
    total = add_up(phone.telecom for phone in phones)
    advance = add_up(phone.advance for phone in phones)
    _write_row(pages, 300.2, "Fees of services at SIM level")
    _write_row(pages, 310.9, "Fees of telecom services", total)
    _write_row(pages, 321.7, "Total", total)
    _write_row(pages, 343.3, "Items that change the amount to pay")
    if advance == ZERO:
        _write_row(pages, 354, "No item changes the amount to pay")
    else:
        _write_row(pages, 354, "Advance used (20% VAT)", advance)
    _write_row(pages, 364.8, "To pay", payable)


def _write_row(pages: Pages, top: float, label: str, amounts: Amounts | None = None) -> None:
    pages.top = top
    pages.label(INDENTED if label in INDENTED_LABELS else LEFT, label, TERM)
    if amounts:
        pages.row(tuple(map(grouped, amounts)), FIRST_RIGHTS, TERM)


def _write_notes(pages: Pages) -> None:
    bill = pages.bill
    notes = map(pages.translate_start, bill.notes)
    pages.write_lines(LEFT, 387.9, tuple(notes), CELL)
    for place, code in enumerate(bill.qr_code):
        pages.write(494.6, 299.8 + NARROW * place, code, QR_CODE)
    hint = " ".join(bill.caption)
    is_translated = hint in bill.labels
    caption = (pages.translate(hint),) if is_translated else bill.caption
    pages.write_lines(494.6, 369.4, caption)
    for number, words in enumerate(bill.mark):
        pages.write(549.9, 505.5 + NARROW * number, words, TINY)
    pages.write(LEFT, 517.2, bill.signature)


def _finish(pages: Pages) -> list[bytes]:
    """Writes the feet and the stray texts, for which all pages have to be there."""
    all_drawings = pages.drawings
    count = len(all_drawings)
    finished = []
    for page, drawings in enumerate(all_drawings, start=1):
        pages.drawings = [drawings]
        _write_foot(pages, page, count)
        ordered = reversed(drawings) if pages.bill.is_reversed else drawings
        finished.append(b"".join(ordered))
    return finished


def _write_foot(pages: Pages, page: int, count: int) -> None:
    left, top = FIRST_NUMBER if page == 1 else OTHER_NUMBER
    number = pages.bill.page_number.format(page=page, count=count)
    pages.write(LEFT, top, pages.bill.program)
    pages.write(left, top + 0.4, number, TINY)
    for stray in pages.bill.extra:
        if stray.page == page:
            pages.write(*stray[1:])
