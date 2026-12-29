"""Warns about numbers that are read although they may be something else than they seem."""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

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


def warn_about_quantity(document: Document, quantity: Text) -> None:
    """Warns about the quantity of an item without a price if it could be a thousand times as much, or as little."""
    if AMBIGUOUS.fullmatch(quantity.text):
        message = f'"{quantity.text}" is read with a decimal point. The item has no price, so no amount proves it.'
        document.warn("ambiguous_number", message, quantity)
