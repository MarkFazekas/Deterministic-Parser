"""Splits the lines of the seller, the payer and the customer into names and addresses."""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Text

POSTAL_CODE = "^[0-9]{4,5}"
TOWN = rf"{POSTAL_CODE}\s[^\W\d]"
# The town of the customer with its postal code, and the street, which can take two lines.
TOWN_AND_STREET = (2, 3)
# The postal code of the payer, which stands below the town and the street. That one can take two lines too.
LAST_LINE = f"{POSTAL_CODE}$"
USUAL_ADDRESS = 3
PAYER_ADDRESS = (USUAL_ADDRESS, USUAL_ADDRESS + 1)
# The tax number, the bank account and the contact, which stand below the address of the seller.
LABELLED_LINES = 3
NAME_AND_ADDRESS = 2


class Party(NamedTuple):
    """The lines of a name and those of an address."""

    name: Sequence[Text]
    address: Sequence[Text]


class Seller(NamedTuple):
    """The lines of the seller."""

    party: Party
    labelled: Sequence[Text]


def split_seller(lines: Sequence[Text]) -> Seller | None:
    """Splits the lines before the postal code of the address, and before the last three, which have a label."""
    labelled = lines[-LABELLED_LINES:]
    top = lines[: -len(labelled)] if labelled else ()
    if [line for line in lines if _has_label(line)] != list(labelled):
        return None
    # Two lines are the name and the address, in whatever form.
    places = [1] if len(top) == NAME_AND_ADDRESS else _find_towns(top)
    party = _split_at(top, places[0]) if places else None
    return Seller(party, labelled) if party else None


def split_buyer(lines: Sequence[Text], postal_code: str) -> Party | None:
    """Finds the line with the postal code and the town, below the name and above the street.

    A street such as "1205 Harbour Avenue" looks the same. Then the place decides, or the postal code of the payer.
    """
    parties = _list_parties(lines)
    possible = [party for party in parties if len(party.address) in TOWN_AND_STREET]
    if len(possible) > 1:
        possible = [party for party in possible if _starts_with(party.address, postal_code)]
    if len(possible) != 1:
        return None
    town, *street = [line.text for line in possible[0].address]
    return None if town in street else possible[0]


def _list_parties(lines: Sequence[Text]) -> Iterable[Party]:
    """Lists what each line with a postal code can make of the lines."""
    parties = (_split_at(lines, place) for place in _find_towns(lines))
    return filter(None, parties)


def split_payer(lines: Sequence[Text], buyer: Party | None) -> Party | None:
    """Splits the lines at the end of the name, which is that of the customer, or else one line."""
    if not get_postal_code(lines):
        return None
    if buyer:
        party = _split_at(lines, len(buyer.name))
        if party and _is_payer(party, _join(buyer.name)):
            return party
    party = _split_at(lines, 1)
    if party is None or len(party.address) != USUAL_ADDRESS:
        return None
    return party


def _is_payer(party: Party, name: str) -> bool:
    has_name = _join(party.name) == name
    return has_name and len(party.address) in PAYER_ADDRESS


def get_postal_code(payer: Sequence[Text]) -> str:
    """Returns the last line of the payer, or nothing if it is no postal code."""
    last = payer[-1] if payer else None
    return last.text if last and last.search(LAST_LINE) else ""


def _split_at(lines: Sequence[Text], place: int) -> Party | None:
    """Splits lines, if there is something on both sides."""
    party = Party(lines[:place], lines[place:])
    return party if all(party) else None


def _find_towns(lines: Sequence[Text]) -> list[int]:
    return [place for place, line in enumerate(lines) if line.search(TOWN)]


def _has_label(line: Text) -> bool:
    return line.search(":") is not None


def _starts_with(lines: Sequence[Text], word: str) -> bool:
    return lines[0].text.split()[0] == word


def _join(lines: Iterable[Text]) -> str:
    return " ".join(line.text for line in lines)
