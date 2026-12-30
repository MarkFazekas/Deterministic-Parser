"""Knows the usual forms of the numbers, and warns about those that have another one."""

from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas import unusual_numbers

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schema import Document, Text

COMPANY_FORM = "[0-9]{8}-[0-9]-[0-9]{2}|[A-Z]{2}[0-9]{8}"
# Stricter than the shared form: letters stand only at the start.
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


def warn_about_form(document: Document, name: str, number: Text) -> None:
    """Warns about a number in another form than usual. A digit or a word could touch it."""
    usual = FORMS.get(name)
    if usual:
        role, form = usual
        unusual_numbers.warn_about_form(document, number, role, form)
