"""Reads the seller, the payer and the customer, and what the other pages repeat of them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    LEFT,
    RIGHT_PART,
    USUAL,
    are_even,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims

PAYER_LEFT = 374.1
PAYER_SIZE = 10
MIDDLE = 340
TAX_FORM = "[0-9]{8}-[0-9]-[0-9]{2}"
BANK_FORM = "^(?:[A-Z]{2}[0-9]{2} ?)?[0-9]{8}(?:-[0-9]{8}){1,2}$"
TAX_NUMBER = "^(?=.*[0-9])[0-9A-Z]+(?:-[0-9A-Z]+)*$"
PHONE = "^[+]?[0-9]+(?:[ /-][0-9]+)*$"
POSTAL_CODE = "^[0-9]{4,5}"
TOWN = rf"{POSTAL_CODE}\s[^\W\d]"
# The town of the customer with its postal code, and the street, which can take two lines.
TOWN_AND_STREET = (2, 3)
# The street, the town and the postal code of the payer.
LAST_LINE = f"{POSTAL_CODE}$"
ADDRESS_LINES = 3


class Block(NamedTuple):
    """Where a party stands: the edges around its lines and the size of the letters."""

    left: float
    # The top and the bottom.
    rows: tuple[float, float]
    size: float = USUAL


SELLER = Block(RIGHT_PART, (18, 81))
OTHER_SELLER = Block(RIGHT_PART, (40, 103))
PAYER_LABEL = Block(RIGHT_PART, (82, 97))
PAYER = Block(PAYER_LEFT, (114, 186), PAYER_SIZE)
BUYER_LABEL = Block(LEFT, (104, 115))
BUYER = Block(LEFT, (115.5, 186))
OTHER_BUYER_LABEL = Block(RIGHT_PART, (104, 115))
OTHER_BUYER = Block(RIGHT_PART, (115.5, 165))
SELLER_LINES = 5


class Party(NamedTuple):
    """The lines of a name and those of an address."""

    name: Sequence[Text]
    address: Sequence[Text]


def find_lines(page: Text, block: Block) -> tuple[Text, ...]:
    """Finds the lines of a block, or none if there is anything else at its place."""
    end = MIDDLE if block.left == LEFT else float("inf")
    top, bottom = block.rows
    rows = page.within(top=top, bottom=bottom)
    lines = rows.within(left=block.left - 1, right=end).lines
    are_lines = all(is_text(line, block.size) for line in lines)
    are_aligned = all(starts_at(line, block.left) for line in lines)
    return lines if are_lines and are_aligned and are_even(lines) else ()


def list_party_labels(page: Text) -> Iterable[Text]:
    """Lists the labels of the parties, which tell the language."""
    yield from (*find_lines(page, PAYER_LABEL), *find_lines(page, BUYER_LABEL))
    seller = find_lines(page, SELLER)
    if len(seller) == SELLER_LINES:
        yield from seller[2:4]


def get_seller(page: Text) -> str:
    """Returns the lines of the seller."""
    return "\n".join(line.text for line in find_lines(page, SELLER))


def read_parties(claims: Claims) -> list[str]:
    """Reads all three, and returns those without a text."""
    page = claims.document.pages[0]
    has_payer = _claim_label(claims, find_lines(page, PAYER_LABEL), labels.PAYER)
    has_buyer = _claim_label(claims, find_lines(page, BUYER_LABEL), labels.BUYER)
    seller = find_lines(page, SELLER)
    if len(seller) == SELLER_LINES:
        _read_seller(claims, seller)
    buyer = _split_buyer(find_lines(page, BUYER)) if has_buyer else None
    if buyer:
        _read_party(claims, "buyer", buyer)
    payer = _split_payer(find_lines(page, PAYER), buyer) if has_payer else None
    if payer:
        _read_party(claims, "payer", payer)
    parties = {"seller": seller, "payer": payer, "buyer": buyer}
    return [role for role, party in parties.items() if not party]


def repeat_parties(claims: Claims, first: Text, page: Text) -> None:
    """Claims the parties at the top of another page if they are those of the first page."""
    has_buyer = _claim_label(claims, find_lines(page, OTHER_BUYER_LABEL), labels.BUYER)
    _repeat(claims, find_lines(first, SELLER), find_lines(page, OTHER_SELLER))
    if has_buyer:
        _repeat(claims, find_lines(first, BUYER), find_lines(page, OTHER_BUYER))


def _repeat(claims: Claims, before: Sequence[Text], lines: Sequence[Text]) -> None:
    """Claims lines that say the same as others, maybe with other line breaks."""
    if _join(lines) == _join(before):
        for line in lines:
            claims.repeat(line, line.text)


def _claim_label(claims: Claims, lines: Sequence[Text], pair: labels.Pair) -> bool:
    """Claims the label above a party, without which nobody knows who it is."""
    if len(lines) != 1:
        return False
    return claims.pair(lines[0], pair)


def _split_buyer(lines: Sequence[Text]) -> Party | None:
    """Finds the line with the postal code and the town, below the name and above the street."""
    towns = [line for line in lines if line.search(TOWN)]
    if len(towns) != 1:
        return None
    town = lines.index(towns[0])
    party = Party(lines[:town], lines[town:])
    if not party.name:
        return None
    return party if len(party.address) in TOWN_AND_STREET else None


def _split_payer(lines: Sequence[Text], buyer: Party | None) -> Party | None:
    """Splits the lines at the end of the name, which is one line, or that of the customer."""
    end = len(lines) - ADDRESS_LINES
    if end < 1:
        return None
    if lines[-1].search(LAST_LINE) is None:
        return None
    party = Party(lines[:end], lines[end:])
    if len(party.name) == 1:
        return party
    buyer_name = _join(buyer.name) if buyer else None
    return party if _join(party.name) == buyer_name else None


def _join(lines: Iterable[Text]) -> str:
    return " ".join(line.text for line in lines)


def _read_party(claims: Claims, role: str, party: Party) -> None:
    claims.texts.party(f"{role}_name", party.name)
    claims.texts.party(f"{role}_address", party.address)


def _read_seller(claims: Claims, lines: Sequence[Text]) -> None:
    fields = claims.document.data
    tax, bank, contact = lines[2:]
    claims.texts.party("seller_name", lines[:1])
    claims.texts.party("seller_address", lines[1:2])
    tax_number = _read_labelled(claims, tax, labels.SELLER_TAX_NUMBER, TAX_NUMBER)
    if tax_number and fields.read("seller_tax_number", tax_number):
        warn_about_form(claims.document, tax_number, "a tax number", TAX_FORM)
    fields.read("seller_bank_account", _read_labelled(claims, bank, labels.BANK_ACCOUNT, BANK_FORM))
    website = contact.search(r"^\S+[.]\S+(?=\s-\s)")
    if website:
        rest = contact.leave_out(website)
        fields.read("seller_website", website)
        fields.read("seller_phone", _read_labelled(claims, rest, labels.CUSTOMER_SERVICE, PHONE))


def _read_labelled(claims: Claims, line: Text, label: Label, form: str) -> Text | None:
    """Claims the label in front of a colon, and returns the value behind it if it has the right form."""
    printed = line.search("^[^:]+:")
    if printed is None:
        return None
    text = line.leave_out(printed).search(form)
    return text if text and claims.label(printed, label) else None
