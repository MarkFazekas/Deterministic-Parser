"""Reads the blocks, the tables and the notes. In an unknown language, the sums must prove what each amount is."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.currencies import list_possible_decimals
from deterministic_parser.schemas.invoice.postal_services.v0001.body import understand_numbers, understand_offices
from deterministic_parser.schemas.invoice.postal_services.v0001.by_label import read_labels
from deterministic_parser.schemas.invoice.postal_services.v0001.by_place import read_places
from deterministic_parser.schemas.invoice.postal_services.v0001.head import read_head
from deterministic_parser.schemas.invoice.postal_services.v0001.notes import read_notes
from deterministic_parser.schemas.invoice.postal_services.v0001.office_check import (
    find_office_mistakes,
    find_other_agreements,
    find_wrong_days,
)
from deterministic_parser.schemas.invoice.postal_services.v0001.sum_check import find_mistakes, is_proof
from deterministic_parser.schemas.invoice.postal_services.v0001.tables import (
    read_details,
    read_items,
    read_offices,
    read_totals,
)
from deterministic_parser.schemas.sums import ROUNDING

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.postal_services.v0001.body import Body
    from deterministic_parser.schemas.invoice.postal_services.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.postal_services.v0001.columns import Blocks


def read_blocks(claims: Claims, blocks: Blocks) -> None:
    """Reads everything between the title and the items, by the labels or by the places."""
    head = read_places(blocks) if claims.is_foreign else read_labels(claims.document, blocks)
    read_head(claims, head)


def read_body(claims: Claims, body: Body) -> None:
    """Reads everything from the items on. The amounts must have the decimals of the currency."""
    currency = claims.squash("currency")
    if currency and body.decimals not in list_possible_decimals(currency):
        return
    is_proved = _check_sums(claims, body)
    if is_proved or not claims.is_foreign:
        read_items(claims, body)
        if body.totals:
            read_totals(claims, body.totals, body.decimals)
        if _check_offices(claims, body) or not claims.is_foreign:
            _read_offices(claims, body)
    read_notes(claims, body.notes, claims.document.pages)


def _check_sums(claims: Claims, body: Body) -> bool:
    """Warns about what does not agree in the items and the totals, and tells whether they prove each other."""
    numbers = understand_numbers(body)
    if numbers is None:
        return False
    for code, message in find_mistakes(numbers):
        claims.document.warn(code, message)
    return is_proof(numbers)


def _check_offices(claims: Claims, body: Body) -> bool:
    """Warns about what does not agree in the tables of the post offices, and tells whether they prove each other."""
    sums = understand_offices(body)
    if sums is None:
        return False
    mistakes = list(find_office_mistakes(sums, understand_numbers(body)))
    mistakes += find_other_agreements(sums, claims.squash("agreement_number"))
    days = list(find_wrong_days(sums))
    for code, message in mistakes:
        claims.document.warn(code, message)
    for message in days:
        claims.document.warn("dates_doubtful", message)
    serious = [mistake for mistake in mistakes if mistake.code != ROUNDING]
    return not days and not serious


def _read_offices(claims: Claims, body: Body) -> None:
    if body.offices.offices:
        read_offices(claims, body.offices.offices, body.decimals)
    if body.offices.details:
        read_details(claims, body.offices.details, body.decimals)
