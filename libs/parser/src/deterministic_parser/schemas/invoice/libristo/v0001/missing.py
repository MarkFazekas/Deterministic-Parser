"""Warns about what the layout always has and a document does not."""

from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims

# What every original has, by the words for it in a message.
ALWAYS: Mapping[str, str] = MappingProxyType(
    {
        "number": "number",
        "issue_date": "date of issue",
        "seller": "seller",
        "seller_company_number": "company number of the seller",
        "seller_tax_number": "tax number of the seller",
        "seller_registration": "registration of the seller",
        "buyer": "buyer",
        "delivery": "delivery address",
        "goods_count": "number of goods",
        "recipient": "recipient",
        "carrier_code": "code of the carrier",
        "items": "items",
        "seller_email": "e-mail address of the seller",
        "seller_phone": "phone number of the seller",
        "seller_website": "web site of the seller",
    }
)
# What every invoice has, and no order.
IN_INVOICES: Mapping[str, str] = MappingProxyType(
    {
        "order_number": "order number",
        "supply_date": "date of supply",
        "vat_rates": "VAT summary",
        "tax_note": "note about the tax",
        "paid": "paid amount",
        "amount_due": "amount to pay",
    }
)


def warn_about_missing(claims: Claims, kind: str | None) -> None:
    """Warns once about all values that are missing, and about an order that has parts of an invoice.

    A document with an unknown title counts as an invoice if it has any part that only an invoice has.
    """
    names = [name for name in IN_INVOICES if name in claims.found]
    if kind == "order" and "order_number" in names:
        # It is the number below the title.
        names.remove("order_number")
    expected = dict(ALWAYS)
    if kind == "invoice" or (kind is None and names):
        expected |= IN_INVOICES
    names_missing = [name for name in expected if name not in claims.found]
    missing = [expected[name] for name in names_missing]
    if missing:
        last = missing.pop()
        listed = f"{', '.join(missing)} and {last}" if missing else last
        message = f"The document has no {listed}, although the layout always has them."
        claims.document.warn("part_missing", message)
    if kind == "order" and names:
        listed = ", ".join(IN_INVOICES[name] for name in names)
        message = f"The title says that this is an order, but it has what only an invoice has: {listed}."
        claims.document.warn("contradictory_kind", message)
