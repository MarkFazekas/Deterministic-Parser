"""Warns about what the layout always has and a document does not."""

from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims

# What every original has, by the words for it in a message.
ALWAYS: Mapping[str, str] = MappingProxyType(
    {
        "invoice_number": "invoice number",
        "seller_name": "name of the seller",
        "seller_address": "address of the seller",
        "seller_account": "bank account",
        "seller_swift": "SWIFT code",
        "seller_iban": "IBAN",
        "seller_tax_number": "tax number of the seller",
        "seller_group_tax_number": "tax number of the group",
        "seller_eu_tax_number": "EU tax number of the seller",
        "issue_date": "issue date",
        "supply_date": "supply date",
        "due_date": "due date",
        "payment_method": "payment method",
        "currency": "currency",
        "order_number": "order number",
        "agreement_number": "agreement number",
        "identifier": "identifier",
        "contract_number": "contract number",
        "mailing_address": "mailing address",
        "site_address": "address of the site",
        "buyer_name": "name of the buyer",
        "buyer_address": "address of the buyer",
        "buyer_code": "code of the buyer",
        "buyer_tax_number": "tax number of the buyer",
        "items": "items",
        "total": "grand total",
        "offices": "post offices",
        "office_details_total": "days of the post offices",
        "seller_name_again": "name of the seller at the end",
    }
)


def warn_about_missing(claims: Claims) -> None:
    """Warns once about all of it. A last page that is lost has the last three."""
    missing = [ALWAYS[name] for name in ALWAYS if name not in claims.found]
    if missing:
        last = missing.pop()
        listed = f"{', '.join(missing)} and {last}" if missing else last
        message = f"The document has no {listed}, although the layout always has them."
        claims.document.warn("part_missing", message)
