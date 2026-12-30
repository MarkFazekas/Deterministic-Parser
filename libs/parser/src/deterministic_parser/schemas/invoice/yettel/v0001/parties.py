"""Reads the seller, the payer and the customer, and what the other pages repeat of them."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.party_lines import (
    get_postal_code,
    split_buyer,
    split_payer,
    split_seller,
)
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
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.yettel.v0001.party_lines import Party, Seller

PAYER_LEFT = 374.1
PAYER_SIZE = 10
MIDDLE = 340
TAX_FORM = "[0-9]{8}-[0-9]-[0-9]{2}"
BANK_FORM = "^(?:[A-Z]{2}[0-9]{2} ?)?[0-9]{8}(?:-[0-9]{8}){1,2}$"
TAX_NUMBER = "^(?=.*[0-9])[0-9A-Z]+(?:-[0-9A-Z]+)*$"
PHONE = "^[+]?[0-9]+(?:[ /-][0-9]+)*$"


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
    seller = split_seller(find_lines(page, SELLER))
    if seller:
        # The label in the last one stands behind a website.
        yield from seller.labelled[:-1]


def get_seller(page: Text) -> str:
    """Returns the lines of the seller."""
    return "\n".join(line.text for line in find_lines(page, SELLER))


def read_parties(claims: Claims) -> list[str]:
    """Reads all three, and returns those without a text."""
    page = claims.document.pages[0]
    seller = find_lines(page, SELLER)
    parts = split_seller(seller)
    if parts:
        _read_seller(claims, parts)
    payer = _take_labelled(claims, PAYER_LABEL, PAYER, labels.PAYER)
    buyer = _take_labelled(claims, BUYER_LABEL, BUYER, labels.BUYER)
    missing = [] if seller else ["seller"]
    return [*missing, *_read_customers(claims, payer, buyer)]


def _read_customers(claims: Claims, payer: Sequence[Text], buyer: Sequence[Text]) -> Iterator[str]:
    """Reads the payer and the buyer, each of which helps to split the other one, and lists what is missing."""
    split = split_buyer(buyer, get_postal_code(payer))
    parties = {"payer": split_payer(payer, split), "buyer": split}
    for role, party in parties.items():
        if party:
            _read_party(claims, role, party)
        else:
            yield role


def _take_labelled(claims: Claims, label: Block, block: Block, pair: labels.Pair) -> Sequence[Text]:
    """Returns the lines of a party if its label stands above them."""
    page = claims.document.pages[0]
    has_label = _claim_label(claims, find_lines(page, label), pair)
    return find_lines(page, block) if has_label else ()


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


def _join(lines: Iterable[Text]) -> str:
    return " ".join(line.text for line in lines)


def _read_party(claims: Claims, role: str, party: Party) -> None:
    claims.texts.party(f"{role}_name", party.name)
    claims.texts.party(f"{role}_address", party.address)


def _read_seller(claims: Claims, seller: Seller) -> None:
    fields = claims.document.data
    tax, bank, contact = seller.labelled
    _read_party(claims, "seller", seller.party)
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
