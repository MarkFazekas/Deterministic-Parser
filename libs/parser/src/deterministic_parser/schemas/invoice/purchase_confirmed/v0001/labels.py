"""The labels of the layout. Most of them can be missing, so only a known wording tells what a label stands for."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label
from deterministic_parser.schemas.free_text import read_free_text

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

TITLE = Label("title", "Your purchase is confirmed")
AMOUNT_PAID = Label("amount paid", "Amount paid")
TAX_NUMBER = Label("tax number of the seller", "Tax #:")
BUYER = Label("buyer", "Purchased By")
DATE = Label("date", "Date")
INVOICE_NUMBER = Label("invoice number", "Invoice #")
TRANSACTION = Label("transaction number", "Transaction no.")
PAYMENT = Label("payment method", "Payment method", "Payment Method")
SUBTOTAL = Label("subtotal", "Subtotal")
COUPON = Label("coupon", "Coupon", "Coupon:")
TAX = Label("tax", "Sales tax")
TOTAL = Label("total", "Total paid")

# In the order of their columns.
DETAILS = (BUYER, DATE, INVOICE_NUMBER, TRANSACTION, PAYMENT)
# Nobody writes these in a name, an address or the name of a product.
CLEAR_LABELS = (TITLE, AMOUNT_PAID, TAX_NUMBER, BUYER, INVOICE_NUMBER, TRANSACTION, PAYMENT, TOTAL)
CLEAR_WORDINGS = tuple(wording for label in CLEAR_LABELS for wording in label.wordings)
# Those that are no part of a name or an address either, in any case.
BLOCK_LABELS = (*CLEAR_LABELS, SUBTOTAL, TAX)
# These are normal words, unless a digit follows.
WORD_LABEL = r"(?<![^\W\d_])(?i:date|coupon)\s?:?\s?[0-9]"
LABELS = (TITLE, AMOUNT_PAID, TAX_NUMBER, *DETAILS, SUBTOTAL, COUPON, TAX, TOTAL)
# Such as "Phone: 5", but not "10:30", "https://shop.example" and "c/o: Sam".
UNKNOWN_LABEL = r"(?<![0-9])(?<![cC]/[oO]):(?=\s|$)"


def has_label(line: Text) -> bool:
    """Tells whether a line of a free text has a known label of the layout, so that it may not be a part of the text."""
    starts = any(_starts_with(line, label) for label in LABELS)
    return starts or _has_wording(line)


def read_block(document: Document, name: str, lines: Sequence[Text]) -> bool:
    """Reads a name or an address, and tells whether it is read.

    The columns stand close to each other, so the label of the next one may have come into a line, as in "Sam Date 5".
    Therefore a usual word with a digit counts in the middle of a line too, which it does not in `read_free_text`.
    """
    has_word = any(line.search(WORD_LABEL) for line in lines)
    if has_word or any(map(_has_wording, lines)):
        return False
    return read_free_text(document, name, lines, clear=BLOCK_LABELS)


def has_any_label(line: Text) -> bool:
    """Tells whether a line has a label anywhere, known or not, so that nobody knows where the value ends."""
    is_known = any(line.find_words(label, any_case=True) for label in LABELS)
    return is_known or line.search(UNKNOWN_LABEL) is not None


def is_number(lines: Sequence[Text]) -> bool:
    """Tells whether the lines have the form of a number: no space, at least one digit and no label."""
    text = "".join(line.text for line in lines)
    has_digit = any(map(str.isdigit, text))
    return has_digit and " " not in text and not any(map(has_any_label, lines))


def _has_wording(line: Text) -> bool:
    """Tells whether a line has a clear label, also behind a stray digit or word, as in "5Tax #:" and "HutTax #:"."""
    return any(wording in line.text for wording in CLEAR_WORDINGS)


def _starts_with(line: Text, label: Label) -> bool:
    """Tells whether a line starts with a label in any case, and not with a word of a sentence such as "Date night"."""
    found = line.find_words(label, any_case=True)
    if found is None or found.left != line.left:
        return False
    rest = line.leave_out(found)
    return not rest or not rest.text[0].isalpha()
