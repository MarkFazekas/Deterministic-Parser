"""Reads the title, the number, the dates and the parties."""

from typing import TYPE_CHECKING, Literal, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.labels import (
    BUYER,
    COMPANY_NUMBER,
    DELIVERY,
    INVOICE,
    ISSUE_DATE,
    LABELS,
    ORDER,
    ORDER_NUMBER,
    SELLER,
    SUPPLY_DATE,
    TAX_NUMBER,
)
from deterministic_parser.schemas.invoice.libristo.v0001.parties import is_country
from deterministic_parser.schemas.invoice.libristo.v0001.values import parse_code, parse_date
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims, Labelled
    from deterministic_parser.schemas.invoice.libristo.v0001.find_top import Top
    from deterministic_parser.schemas.invoice.libristo.v0001.parties import Buyer, Party

    type Kind = Literal["invoice", "order"]

KINDS: tuple[tuple[Label, Kind], ...] = ((INVOICE, "invoice"), (ORDER, "order"))
SIGN = "^#"
NUMBER_FORM = "[0-9]{7,10}"


class NumberField(NamedTuple):
    """A number of a party: the end of its name in the data, its label and its usual form."""

    name: str
    label: Label
    form: str


FIELDS = (
    NumberField("company_number", COMPANY_NUMBER, "[0-9]{8}|[0-9]{2}-[0-9]{2}-[0-9]{6}"),
    NumberField("tax_number", TAX_NUMBER, "[A-Z]{2}[0-9]{8}"),
)


def read_top(claims: Claims, top: Top) -> Kind | None:
    """Reads everything above the packing line, and returns the kind if the title is a known one."""
    kind = _read_title(claims, top.title)
    _read_number(claims, top.number, kind)
    _read_fields(claims, top)
    if top.seller:
        _read_party(claims, "seller", top.seller.party, SELLER)
        claims.read_block("seller_registration", top.seller.registration)
    if top.buyer:
        _read_buyer(claims, top.buyer)
    return kind


def _read_fields(claims: Claims, top: Top) -> None:
    order_number = top.order_number
    # The number of an order is that below its title.
    if "order_number" not in claims.found:
        claims.read_field("order_number", order_number, ORDER_NUMBER, parse_code)
        if order_number and claims.found.get("order_number") == order_number.rest.text:
            warn_about_form(claims.document, order_number.rest, "the number of an order")
    claims.read_field("issue_date", top.issue_date, ISSUE_DATE, parse_date)
    claims.read_field("supply_date", top.supply_date, SUPPLY_DATE, parse_date)


def _read_title(claims: Claims, title: Text | None) -> Kind | None:
    """Reads the title as it is printed. One that is a label of something else stays a leftover."""
    if title is None:
        return None
    others = [label for label in LABELS if label not in {INVOICE, ORDER}]
    is_other = any(label.resembles(title.text) for label in others)
    if is_other or title.search("[0-9:]"):
        return None
    claims.read("title", title)
    for label, kind in KINDS:
        if label.is_known(title.text):
            claims.derive("kind", kind)
            return kind
    message = f'"{title.text}" is not a known title, so `kind` is empty; it may be an invoice or an order.'
    claims.document.warn("unknown_kind", message, title)
    return None


def _read_number(claims: Claims, printed: Text | None, kind: Kind | None) -> None:
    sign = printed.search(SIGN) if printed else None
    if printed is None or sign is None:
        return
    number = printed.leave_out(sign)
    if claims.read("number", number, convert=parse_code):
        claims.fix(sign)
        warn_about_form(claims.document, number, "the number of a document", NUMBER_FORM)
        if kind:
            claims.derive(f"{kind}_number", number.text)


def _read_buyer(claims: Claims, buyer: Buyer) -> None:
    if buyer.party is None:
        return
    _read_party(claims, "buyer", buyer.party, BUYER)
    if claims.label(buyer.delivery_label, DELIVERY):
        _read_address(claims, "delivery", buyer.delivery)


def _read_party(claims: Claims, name: str, party: Party, label: Label) -> None:
    if claims.label(party.label, label):
        _read_address(claims, name, party.lines)
    for number, field in zip(party.numbers, FIELDS, strict=False):
        _read_party_number(claims, name, number, field)


def _read_address(claims: Claims, name: str, lines: Sequence[Text]) -> None:
    is_read = claims.read_block(name, lines)
    if is_read and not is_country(lines[-1]):
        message = (
            f"The last line of the field `{name}` is not the code of a country, although the layout always has one."
        )
        claims.document.warn("part_missing", message, lines[-1])


def _read_party_number(claims: Claims, party: str, number: Labelled, field: NumberField) -> None:
    name = f"{party}_{field.name}"
    claims.read_field(name, number, field.label, parse_code)
    if name in claims.found:
        warn_about_form(claims.document, number.rest, "a number at this place", field.form)
