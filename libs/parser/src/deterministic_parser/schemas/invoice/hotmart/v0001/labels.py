"""The labels of the layout, and when a text may be one of them."""

from itertools import product
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Text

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
COLUMNS = (
    NUMBER_COLUMN,
    ITEM_COLUMN,
    Label("quantity", "Quantity"),
    Label("unit price", "Unit Price"),
    Label("total of the item", "Total"),
)
# In the order in which they are printed, and all of them always are.
SUBTOTAL = Label("subtotal", "Subtotal")
TAX = Label("tax", "VAT Total")
INSTALLMENT_FEE = Label("installment fee", "Installment fee", "Interest Total")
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
    TOTAL,
    HELP,
)
# Words such as "Total" can start any text, but nobody starts one with these.
CLEAR_LABELS = (
    *(label for _, label in NUMBERS),
    BUYER,
    SELLER_VAT,
    EMAIL,
    SUBTOTAL,
    TAX,
    INSTALLMENT_FEE,
    TOTAL,
    HELP,
)


class Language(NamedTuple):
    """Tells which wordings are accepted."""

    is_foreign: bool

    def claim(self, document: Document, text: Text | None, label: Label) -> bool:
        """Claims a label. An unknown wording means something else, unless the whole document has only unknown ones."""
        accept = document.label_by_place if self.is_foreign else document.label
        return accept(text, label)


def find_language(printed: Iterable[Text]) -> Language:
    """Decides by all labels of the document: a single known one is enough for the known language."""
    # The "#" is the same in every language.
    known = [label for label in LABELS if label is not NUMBER_COLUMN]
    wordings = [text.text for text in printed]
    pairs = product(known, wordings)
    is_known = any(label.resembles(wording) for label, wording in pairs)
    return Language(is_foreign=not is_known)


def starts_with(text: Text, label: Label) -> bool:
    """Tells whether a text starts with a known wording of a label."""
    found = text.find_words(label)
    return found is not None and found.left == text.left


def has_label(text: Text) -> bool:
    """Tells whether a text starts with a clear label. Then nobody can tell whether it is a part of a free text."""
    return any(starts_with(text, label) for label in CLEAR_LABELS)
