"""Warns about what the layout always has and a document does not."""

from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims

# What every original has, by the words for it in a message.
ALWAYS: Mapping[str, str] = MappingProxyType(
    {
        "seller_name": "name of the seller",
        "seller_address": "address of the seller",
        "seller_tax_number": "tax number of the seller",
        "seller_website": "web site of the seller",
        "buyer_name": "name of the buyer",
        "buyer_address": "address of the buyer",
        "invoice_number": "invoice number",
        "waybill_number": "waybill number",
        "issue_date": "issue date",
        "due_date": "due date",
        "sender_iata_code": "IATA code of the sender",
        "consignee_iata_code": "IATA code of the consignee",
        "identification_number": "identification number",
        "supply_date": "supply date",
        "items": "items",
        "vat_rates": "VAT rates",
        "currency": "currency",
        "page_number": "page number",
    }
)


def warn_about_missing(claims: Claims) -> None:
    """Warns once about all values that are missing, and about each number that is not at all of its places."""
    missing = [ALWAYS[name] for name in ALWAYS if name not in claims.found]
    if missing:
        last = missing.pop()
        listed = f"{', '.join(missing)} and {last}" if missing else last
        message = f"The document has no {listed}, although the layout always has them."
        claims.document.warn("part_missing", message)
    for name in sorted(claims.lonely):
        message = f"The {ALWAYS[name]} is not at each of its three places."
        claims.document.warn("part_missing", message)
