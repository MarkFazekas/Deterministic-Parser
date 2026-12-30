"""Reads the seller, and the consignee, who is the buyer and stands at two places."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Titled
from deterministic_parser.schemas.invoice.dhl_duty.v0001.labels import BUYER_TAX_NUMBER, CLEAR_LABELS, STATUS
from deterministic_parser.schemas.invoice.dhl_duty.v0001.values import parse_number, parse_website
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.places import Sheet

BUYER_LINES = 5
CONSIGNEE_LINES = 4
# The layout leaves this line of an address, counted from 0, empty if the address has no third line. No other one can be empty.
EMPTY_LINE = 1
COMPANY_FORM = "[0-9]{8}-[0-9]-[0-9]{2}|[A-Z]{2}[0-9]{8}"


class Party(NamedTuple):
    """The lines of a name with an address."""

    name: Text | None = None
    address: Sequence[Text] = ()
    tax_number: Titled | None = None


def find_buyer(sheet: Sheet) -> Party:
    """Finds the buyer, whose last line can be the tax number."""
    name, *lines = _find_lines(sheet, "buyer", BUYER_LINES)
    last = lines[-1] if lines else None
    # The labels tell the language only after they are found, so this one is known by its colon.
    label = last.search("^[^:0-9]+:") if last else None
    if last is None or label is None:
        return _make_party(name, lines)
    tax_number = Titled(label, last.leave_out(label))
    return _make_party(name, lines[:-1])._replace(tax_number=tax_number)


def read_parties(claims: Claims, buyer: Party) -> None:
    """Reads all three blocks, and compares the two of the consignee."""
    sheet = claims.sheet
    _read_lines(claims, "seller_name", [sheet.find("seller_name")])
    address = [sheet.find(line) for line in ("seller_street", "seller_town")]
    # A single line would be a part of an address.
    if all(address):
        _read_lines(claims, "seller_address", address)
    _read_tax_number(claims, "seller_tax_number", sheet.find("seller_tax_number"))
    claims.read("seller_website", sheet.find("seller_website"), convert=parse_website)
    _read_party(claims, "buyer", buyer)
    if buyer.tax_number and claims.label(buyer.tax_number.label, BUYER_TAX_NUMBER):
        _read_tax_number(claims, "buyer_tax_number", buyer.tax_number.rest)
    name, *lines = _find_lines(sheet, "consignee", CONSIGNEE_LINES)
    _read_party(claims, "consignee", _make_party(name, lines))
    for part in ("name", "address"):
        first = claims.found.get(f"buyer_{part}")
        if first != claims.found.get(f"consignee_{part}"):
            message = f"The {part} of the consignee is not the same at both places of the page."
            claims.document.warn("parties_differ", message)


def _find_lines(sheet: Sheet, role: str, count: int) -> list[Text | None]:
    """Finds the name and the lines below it, without the empty ones at the end."""
    places = [f"{role} {number}" for number in range(count)]
    lines = list(map(sheet.find, places))
    while len(lines) > 1 and lines[-1] is None:
        lines.pop()
    return lines


def _make_party(name: Text | None, lines: Sequence[Text | None]) -> Party:
    """Makes a party without its address if a line of that is missing."""
    empty = [number for number, line in enumerate(lines) if line is None]
    is_usual = not empty or empty == [EMPTY_LINE]
    address = [line for line in lines if line]
    return Party(name, address if is_usual else ())


def _read_party(claims: Claims, role: str, party: Party) -> None:
    if claims.label_at(role):
        _read_lines(claims, f"{role}_name", [party.name])
        _read_lines(claims, f"{role}_address", party.address)


def _read_lines(claims: Claims, name: str, lines: Sequence[Text | None]) -> None:
    printed = [line for line in lines if line]
    if printed and read_free_text(claims.document, name, printed, clear=CLEAR_LABELS):
        claims.found[name] = "\n".join(line.text for line in printed)
        STATUS.warn_about_lines(claims.document, printed)


def _read_tax_number(claims: Claims, name: str, number: Text | None) -> None:
    claims.read(name, number, convert=parse_number)
    if number and name in claims.found:
        warn_about_form(claims.document, number, "a tax number", COMPANY_FORM)
