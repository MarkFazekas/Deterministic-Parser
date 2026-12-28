"""The labels of the layout, and what tells whether a free text has one."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

TITLE = Label("title", "Invoice")
GREETING = Label("greeting", "Hey")
INVOICE_NUMBER = Label("invoice number", "INVOICE NO.")
ITEMS = Label("items", "ITEMS ORDERED")
QUANTITY = Label("quantity", "Quantity:")
ADJUSTMENT = Label("adjustment", "Adjustments (Coupon)")
TOTAL = Label("total", "Order Total")
EXPORTER = Label("exporter address", "EXPORTER ADDRESS")
BILLING = Label("billing address", "BILLING ADDRESS")
# The title and the greeting are usual words, which a name or an address may have too.
CLEAR_LABELS = (INVOICE_NUMBER, ITEMS, QUANTITY, ADJUSTMENT, TOTAL, EXPORTER, BILLING)
LABELS = (TITLE, GREETING, *CLEAR_LABELS)
# Such as "VAT ID: 17", and not such as "c/o: Sam".
UNKNOWN_LABEL = r"^(?![cC]/[oO]:)[^\W\d][^:]*:(?=\s|$)"


def claim_label(document: Document, text: Text | None, label: Label, *, is_foreign: bool) -> bool:
    """Claims a label. In an unknown language its place says what it is, but a text with a digit is no label."""
    if not is_foreign:
        return document.label(text, label)
    if text is None or text.search("[0-9]"):
        return False
    return document.label_by_place(text, label)


def has_label(text: Text) -> bool:
    """Tells whether a text has a label anywhere. Then nobody can tell whether it is a part of a free text."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)


def read_free_text(document: Document, name: str, lines: Sequence[Text]) -> None:
    """Reads lines without labels, such as an address. One with an unknown label is read too, but with a warning."""
    if any(map(has_label, lines)):
        return
    document.data.read(name, *lines)
    for line in lines:
        if line.search(UNKNOWN_LABEL):
            message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
            document.warn("labelled_line_in_text", message, line)
