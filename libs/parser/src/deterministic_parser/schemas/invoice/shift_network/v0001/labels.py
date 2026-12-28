"""The labels of the layout, and whether the document is in a language that they do not know."""

import re
from itertools import product
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

TITLE = Label("title", "Invoice")
ISSUE_DATE = Label("issue date", "Date")
INVOICE_NUMBER = Label("invoice number", "Invoice #")
DUE_DATE = Label("due date", "Due Date")
BUYER = Label("buyer", "TO:")
COUNT = Label("quantity", "Qty")
DESCRIPTION = Label("description", "Description")
PRICE = Label("unit price", "Unit Price")
ITEM_TOTAL = Label("total of an item", "Total")
COLUMNS = (COUNT, DESCRIPTION, PRICE, ITEM_TOTAL)
TOTAL = Label("total", "Total Purchases")
PAYMENTS = Label("payments", "Payments Made")
TOTAL_PAYMENTS = Label("total of the payments", "Total Payments & Adjustments")
DUES = Label("payments due", "Payments Due")
OUTSTANDING_BALANCE = Label("outstanding balance", "Outstanding Balance")
BALANCE_DUE = Label("balance due now", "Balance Due Now")
# In the order in which they are printed. A paragraph disappears when it is empty.
CLOSING = (
    ("access_url", Label("access", "Access to Your Purchase:")),
    ("offers_url", Label("offers", "Explore additional online programs and featured offerings here:")),
    ("contact_email", Label("support email", "Customer Support Email:")),
    ("contact_phone", Label("support phone", "Customer Support Phone:")),
)
LABELS = (
    TITLE,
    ISSUE_DATE,
    INVOICE_NUMBER,
    DUE_DATE,
    BUYER,
    *COLUMNS,
    TOTAL,
    PAYMENTS,
    TOTAL_PAYMENTS,
    DUES,
    OUTSTANDING_BALANCE,
    BALANCE_DUE,
    *(label for _, label in CLOSING),
)
# Another wording does not change what these columns are.
HARMLESS = frozenset((COUNT, DESCRIPTION))
# Other languages have these words too, so they do not tell the language.
SHARED = frozenset((ISSUE_DATE, DESCRIPTION, ITEM_TOTAL))
# Words such as "Date" can start any text, but nobody starts one with these.
CLEAR = (
    INVOICE_NUMBER,
    DUE_DATE,
    BUYER,
    PRICE,
    DUES,
    PAYMENTS,
    TOTAL,
    TOTAL_PAYMENTS,
    OUTSTANDING_BALANCE,
    BALANCE_DUE,
    *(label for _, label in CLOSING),
)

# Some words and a colon, but not the start of a web address.
WORDS = r"[^\W\d_][^:0-9(),]{0,40}:(?!//)"


class Labels(NamedTuple):
    """Claims labels. All of them are always printed, so an unknown wording beside known ones means something else."""

    document: Document
    is_foreign: bool

    def claim(self, text: Text, label: Label) -> bool:
        """Claims a label if it is certain what it is."""
        is_clear = self.is_foreign or label in HARMLESS
        if is_clear and _is_plain(text):
            return self.document.label_by_place(text, label)
        return self.document.label(text, label)


def _is_plain(text: Text) -> bool:
    """Tells whether an unknown wording can be only a label: it has no digits, and both ends have the same size."""
    ends = filter(None, map(text.search, (r"^\S", r"\S$")))
    sizes = {round(end.size, 1) for end in ends}
    return len(sizes) == 1 and text.search("[0-9]") is None


def is_any_known(texts: Sequence[Text]) -> bool:
    """Tells whether one of the texts has a known wording, so that the language is known."""
    telling = [label for label in LABELS if label not in SHARED]
    pairs = product(texts, telling)
    return any(text.find_words(label) for text, label in pairs)


def has_label(text: Text) -> bool:
    """Tells whether a text starts with a clear label. Then nobody can tell whether it is a part of a free text."""
    found = filter(None, map(text.find_words, CLEAR))
    return any(label.left == text.left for label in found)


def contains_label(text: Text) -> bool:
    """Tells whether a text has a clear label anywhere, in upper or lower case."""
    return _contains(text, CLEAR)


def is_labelled(text: Text) -> bool:
    """Tells whether a text looks like an unknown label with a value, such as `VAT ID: 5`."""
    return text.search(f"^{WORDS}") is not None


def has_unknown_label(text: Text) -> bool:
    """Tells whether a text has something like `Fax: 5` anywhere outside of brackets."""
    outside = re.sub(r"\([^()]*\)", " ", text.text)
    return re.search(WORDS, outside) is not None


def is_plain_number(text: Text) -> bool:
    """Tells whether a text can be only the number of an invoice, because no label is in it."""
    return text.search(WORDS) is None and not _contains(text, LABELS)


def _contains(text: Text, labels: Sequence[Label]) -> bool:
    return any(text.find_words(label, any_case=True) for label in labels)
