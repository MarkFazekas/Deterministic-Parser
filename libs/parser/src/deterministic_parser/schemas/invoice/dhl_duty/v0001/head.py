"""Reads what stands above the items: the numbers and dates of the invoice and the details of the shipment."""

from datetime import date
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import BARCODE
from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import INVOICE
from deterministic_parser.schemas.invoice.dhl_duty.v0001.values import (
    parse_code,
    parse_date,
    parse_iata_code,
    parse_number,
    parse_waybill_number,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Mapping

    from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims, Convert

PARTNER_FORM = "[A-Z]+(?:-[A-Z]+)*"
DETAILS: Mapping[str, Convert] = MappingProxyType(
    {
        "partner_code": parse_code,
        "invoice_number": parse_number,
        "waybill_number": parse_waybill_number,
        "issue_date": parse_date,
        "due_date": parse_date,
    }
)
SHIPMENT: Mapping[str, Convert] = MappingProxyType(
    {
        "sender_iata_code": parse_iata_code,
        "consignee_iata_code": parse_iata_code,
        "identification_number": parse_number,
        "supply_date": parse_date,
    }
)


def read_head(claims: Claims) -> None:
    """Reads the title, the details beside the buyer and those of the shipment."""
    _read_title(claims)
    for name, convert in DETAILS.items():
        claims.read_field(name, convert)
        colon = claims.sheet.find(f"{name} colon")
        if colon:
            claims.document.fixed_text(colon, ":")
    _check_partner_code(claims)
    claims.repeat(claims.sheet.find("waybill_barcode"), "waybill_number", BARCODE)
    _check_dates(claims)
    _read_shipment(claims)


def _read_title(claims: Claims) -> None:
    title = claims.sheet.find("title")
    if title is None or title.search("[0-9:]"):
        return
    if INVOICE.is_known(title.text):
        claims.read("title", title)
        claims.document.data.derive("kind", "invoice")
    elif claims.is_foreign:
        claims.read("title", title)
        message = f'"{title.text}" is not a known title, so `kind` is empty; it may be an invoice or something else.'
        claims.document.warn("unknown_kind", message, title)


def _read_shipment(claims: Claims) -> None:
    claims.label_at("shipment")
    # No document has a value behind this label, so nobody knows its form, and a text there stays a leftover.
    claims.label_at("contents")
    for name, convert in SHIPMENT.items():
        claims.read_field(name, convert)


def _check_partner_code(claims: Claims) -> None:
    """Warns about a digit in the code, which no document has. Nothing else shows that something touches it."""
    code = claims.sheet.find("partner_code")
    if code and "partner_code" in claims.found:
        warn_about_form(claims.document, code, "a partner code", PARTNER_FORM)


def _check_dates(claims: Claims) -> None:
    found = claims.found
    issued = found.get("issue_date")
    due = found.get("due_date")
    if not isinstance(issued, date) or not isinstance(due, date):
        return
    if due < issued:
        claims.document.warn("dates_doubtful", f"The due date {due} is before the issue date {issued}.")
