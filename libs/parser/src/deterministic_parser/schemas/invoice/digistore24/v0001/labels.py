"""The labels of the layout, and what the title says about the others."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from deterministic_parser.schema import Text

TITLE = Label("title", "Tax Invoice", "Credit note due to cancellation")
INVOICE_NUMBER = Label("invoice number", "Invoice no:")
CREDIT_NOTE_NUMBER = Label("credit note number", "Credit note no.:")
# In the order in which they are printed, below the number of the document. A line disappears when it is empty.
OTHER_NUMBERS = (
    ("order_number", Label("order number", "Order no:")),
    ("customer_number", Label("customer number", "Customer no:")),
    ("original_invoice_number", Label("original invoice number", "Original invoice no:")),
)
COLUMNS = (
    Label("product", "Product"),
    Label("unit price", "Unit price"),
    Label("quantity", "Quantity"),
    Label("total price", "Total price"),
)
DISCOUNT = Label("discount", "Discount", "Discount code")
NET_SUM = Label("net sum", "Net sum:", "Credit note amount (net):")
TAX = Label("tax", "VAT")
TOTAL = Label("total", "Total sum:", "Payout amount:")
TOTAL_LABELS = (NET_SUM, TAX, TOTAL)
SERVICE_DATE = Label("service date", "Date of service performance:")
CONDITIONS = Label("payment conditions", "You have agreed to the following payment conditions:")
LABELS = (
    TITLE,
    INVOICE_NUMBER,
    CREDIT_NOTE_NUMBER,
    *(label for _, label in OTHER_NUMBERS),
    *COLUMNS,
    DISCOUNT,
    *TOTAL_LABELS,
    SERVICE_DATE,
    CONDITIONS,
)


class Kind(NamedTuple):
    """An invoice or a credit note, whose labels differ."""

    name: str
    title: str
    number: Label
    net_sum: str
    total: str


KINDS = (
    Kind("invoice", "Tax Invoice", INVOICE_NUMBER, "Net sum:", "Total sum:"),
    Kind(
        "credit note",
        "Credit note due to cancellation",
        CREDIT_NOTE_NUMBER,
        "Credit note amount (net):",
        "Payout amount:",
    ),
)
# Words such as "Product" can be in any text, but nobody writes these into one.
CLEAR_LABELS = (
    INVOICE_NUMBER,
    CREDIT_NOTE_NUMBER,
    *(label for _, label in OTHER_NUMBERS),
    NET_SUM,
    TOTAL,
    SERVICE_DATE,
    CONDITIONS,
)
CLEAR_WORDINGS = ("Discount code", *(wording for label in CLEAR_LABELS for wording in label.wordings))


def starts_with(text: Text, wording: Label | str) -> bool:
    """Tells whether a text starts with a wording, or with any known one of a label."""
    found = text.find_words(wording)
    return found is not None and found.left == text.left


def has_label(text: Text) -> bool:
    """Tells whether a text starts with a clear label. Then nobody can tell whether it is a part of a free text."""
    found = [wording for wording in CLEAR_WORDINGS if text and starts_with(text, wording)]
    return bool(found)
