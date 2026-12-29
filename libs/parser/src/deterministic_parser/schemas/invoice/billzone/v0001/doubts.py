"""Warns about what is read although it may be something else than it seems.

A way of payment has no list of known wordings, because the originals print it in their own language. So only a word
about the state of the document, such as "settled", causes a warning there.
"""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.billzone.v0001.reader import find_status_words, list_words

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from deterministic_parser.schema import Document, Text

COMPANY_FORM = "[0-9]{8}-[0-9]-[0-9]{2}|[A-Z]{2}[0-9]{8}"
# Letters stand only before the digits, so a word that touches the end is noticed.
CODE_FORM = "(?:[A-Z]+[/-]?)?[0-9]+(?:[/-][0-9]+)*"
# By the field, what the number is and its usual form.
FORMS: Mapping[str, tuple[str, str]] = MappingProxyType(
    {
        "seller_numbers": ("a number of a company", COMPANY_FORM),
        "buyer_tax_number": ("a tax number", "[0-9]{8}-[0-9]-[0-9]{2}"),
        "buyer_vat_id": ("a VAT number", "[A-Z]{2}[0-9]{8}"),
        "buyer_code": ("a code of a customer", CODE_FORM),
        "invoice_number": ("an invoice number", CODE_FORM),
    }
)
CARD = re.compile(r"\b(?:credit|debit) card\b")
# "1.000" is one with three decimals here, and a thousand in other countries. "1,000" is the opposite.
AMBIGUOUS = re.compile("[1-9][0-9]{0,2}[.,][0-9]{3}")


def warn_about_form(document: Document, name: str, number: Text) -> None:
    """Warns about a number in another form than usual. A digit or a word could touch it."""
    if name not in FORMS:
        return
    role, form = FORMS[name]
    if not re.fullmatch(form, number.text):
        message = f'"{number.text}" does not have the usual form of {role}, so check that nothing touches it.'
        document.warn("unusual_number", message, number)


def warn_about_comment(document: Document, lines: Iterable[Text]) -> None:
    """Warns about each line with a word about the state of the document, such as "This invoice is void"."""
    for line in lines:
        # "Not" alone is in many sentences.
        if find_status_words(line.text) - {"not"}:
            _warn_about_state(document, line)


def warn_about_lines(document: Document, lines: Iterable[Text]) -> None:
    """Warns about each line of a name or an address that has nothing but such words."""
    for line in lines:
        words = set(list_words(line.text))
        if words and words <= find_status_words(line.text):
            _warn_about_state(document, line)


def warn_about_method(document: Document, method: Text) -> None:
    """Warns about a way of payment such as "Already settled" and "CREDIT NOTE", but not "Credit card"."""
    if find_status_words(CARD.sub("", method.text.casefold())):
        _warn_about_state(document, method)


def warn_about_quantity(document: Document, quantity: Text) -> None:
    """Warns about the quantity of an item without a price if it could be a thousand times as much, or as little."""
    if AMBIGUOUS.fullmatch(quantity.text):
        message = f'"{quantity.text}" is read with a decimal point. The item has no price, so no amount proves it.'
        document.warn("ambiguous_number", message, quantity)


def _warn_about_state(document: Document, line: Text) -> None:
    message = f'"{line.text}" may say something about the state of the invoice, such as that it is not valid.'
    document.warn("unknown_message", message, line)
