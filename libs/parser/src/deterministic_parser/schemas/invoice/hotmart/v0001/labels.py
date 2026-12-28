"""The labels of the layout, and when a text may be one of them."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE = Label("title", "Invoice")
# In the order in which they are printed. Only the first line is always there.
NUMBERS = (
    ("invoice_number", Label("invoice number", "Invoice #")),
    ("transaction_number", Label("transaction number", "Transaction #")),
    ("statement_descriptor", Label("statement descriptor", "Statement Descriptor")),
    ("purchase_date", Label("purchase date", "Purchase date")),
    ("issue_date", Label("issue date", "Issue Date")),
)
BUYER = Label("buyer", "Bill To")
SELLER_VAT = Label("VAT number of the seller", "VAT#")
EMAIL = Label("e-mail address of the buyer", "E-Mail:")
BUYER_VAT = Label("VAT number of the buyer", "VAT")
NUMBER_COLUMN = Label("number of the item", "#")
ITEM_COLUMN = Label("item", "Item")
UNIT_PRICE = Label("unit price", "Unit Price")
COLUMNS = (
    NUMBER_COLUMN,
    ITEM_COLUMN,
    Label("quantity", "Quantity"),
    UNIT_PRICE,
    Label("total of the item", "Total"),
)
# In the order in which they are printed, and all of them always are.
SUBTOTAL = Label("subtotal", "Subtotal")
TAX = Label("tax", "VAT Total")
INSTALLMENT_FEE = Label("installment fee", "Installment fee")
# Older invoices print this row instead of the one above, and nothing tells whether the two mean the same.
INTEREST = Label("interest", "Interest Total")
TOTAL = Label("paid amount", "Amount is paid in full")
HELP = Label("help center", "If you have any questions, access our Help Center")
LABELS = (
    TITLE,
    *(label for _, label in NUMBERS),
    BUYER,
    SELLER_VAT,
    EMAIL,
    BUYER_VAT,
    *COLUMNS,
    SUBTOTAL,
    TAX,
    INSTALLMENT_FEE,
    INTEREST,
    TOTAL,
    HELP,
)
# Nobody writes these into a text. Words such as "Total" can be in any text.
CLEAR_LABELS = (
    *(label for _, label in NUMBERS),
    BUYER,
    SELLER_VAT,
    EMAIL,
    UNIT_PRICE,
    SUBTOTAL,
    TAX,
    INSTALLMENT_FEE,
    INTEREST,
    TOTAL,
    HELP,
)
# The other labels, if something else than a word follows, such as "Total 7" and "VAT: 5".
SHORT_LABEL = r"(?i)^(?:invoice|vat|item|quantity|total)(?!\s*[^\W\d_])(?!\w)"
# A colon after a word, as in "Phone: 5", but not one in a time or in a web address.
COLON = r"(?<![0-9])(?<![cC]/[oO]):(?!//)|(?<=[0-9]):(?![0-9])"
LABELLED_LINE = rf"^[^\W\d_][^:]*(?:{COLON})"


def has_label(text: Text) -> bool:
    """Tells whether a text has a known label in it. Then nobody can tell whether it is all one text."""
    has_clear = any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)
    return has_clear or text.search(SHORT_LABEL) is not None


def has_any_label(text: Text) -> bool:
    """Tells whether a value has any known label in it, or one that nobody knows."""
    has_known = any(text.find_words(label, any_case=True) for label in LABELS)
    return has_known or text.search(COLON) is not None
