"""Reads the labelled values of the first page, and what the other pages repeat of them."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.yettel.v0001 import labels
from deterministic_parser.schemas.invoice.yettel.v0001.places import (
    LEFT,
    RIGHT_PART,
    RIGHT_VALUE,
    USUAL,
    VALUE_LEFT,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.yettel.v0001.values import (
    USUAL_CODE,
    parse_code,
    parse_date,
    parse_method,
)
from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.yettel.v0001.claims import Claims

# From the top of a row to its next one, at most, and from there to the middle of its letters.
ROW = 10
PERIOD = 188
ISSUED = 199
DUE = 210
SUPPLIED = 220.5
METHOD = 231.5
LAST = 243
HEAD_PERIOD = 113
HEAD_ISSUED = 124
HEAD_NUMBER = 134.5
HEAD_LAST = 146


class Place(NamedTuple):
    """Where a label and its value stand, by the top of the row and the left edges of both."""

    pair: labels.Pair
    # That of the field, or of both dates of the period.
    name: str
    top: float
    bottom: float
    left: float = LEFT
    value_left: float = VALUE_LEFT


class Term(NamedTuple):
    """A label with its value, which can be missing."""

    label: Text
    text: Text | None


FIRST_PLACES = (
    Place(labels.PERIOD, "period", PERIOD, ISSUED),
    Place(labels.ISSUE_DATE, "issue_date", ISSUED, DUE),
    Place(labels.DUE_DATE, "due_date", DUE, SUPPLIED),
    Place(labels.SUPPLY_DATE, "supply_date", SUPPLIED, METHOD),
    Place(labels.PAYMENT_METHOD, "payment_method", METHOD, LAST),
    Place(labels.INVOICE_NUMBER, "invoice_number", DUE, SUPPLIED, RIGHT_PART, RIGHT_VALUE),
    Place(labels.CUSTOMER_NUMBER, "customer_number", SUPPLIED, METHOD, RIGHT_PART, RIGHT_VALUE),
    Place(labels.BILLING_ID, "billing_id", METHOD, LAST, RIGHT_PART, RIGHT_VALUE),
)
HEAD_PLACES = (
    Place(labels.PERIOD, "period", HEAD_PERIOD, HEAD_ISSUED),
    Place(labels.ISSUE_DATE, "issue_date", HEAD_ISSUED, HEAD_NUMBER),
    Place(labels.INVOICE_NUMBER, "invoice_number", HEAD_NUMBER, HEAD_LAST),
)
# The brand stands in front of both labels of the customer number, or this word if there is none.
NO_BRAND = "Customer"
CUSTOMER_LABEL = re.compile("(?P<first>[^/]+)/(?P<brand>[^/]+) ID")


def find_term(page: Text, place: Place) -> Term | None:
    """Finds a label and its value. Only a space can be between them, so the place tells where the value starts."""
    row = page.within(top=place.top, bottom=place.bottom)
    # The value of a term ends before the terms on the right.
    end = RIGHT_PART if place.left == LEFT else float("inf")
    middle = place.value_left - 1
    label = row.within(left=place.left - 1, right=middle)
    text = row.within(left=middle, right=end - 1)
    if not _is_at(label, place.left):
        return None
    if text and not _is_at(text, place.value_left):
        return None
    return Term(label, text or None)


def list_term_labels(page: Text) -> Iterator[Text]:
    """Lists the labels of the first page, which tell the language."""
    terms = (find_term(page, place) for place in FIRST_PLACES)
    yield from (term.label for term in terms if term)


def read_terms(claims: Claims, seller: str) -> list[str]:
    """Reads the terms of the first page, and returns the roles of those without a value."""
    page = claims.document.pages[0]
    missing = []
    for place in FIRST_PLACES:
        term = find_term(page, place)
        if term is None or term.text is None:
            missing.append(place.pair.first.role)
        if term and _claim_label(claims, place, term.label, seller) and term.text:
            _read_term(claims, place.name, term.text)
    _check_dates(claims)
    return missing


def repeat_terms(claims: Claims, first: Text, page: Text) -> None:
    """Claims the terms at the top of another page if they are those of the first page."""
    printed = {place.name: find_term(first, place) for place in FIRST_PLACES}
    for place in HEAD_PLACES:
        term = find_term(page, place)
        before = printed[place.name]
        if term is None or _get_text(term) != _get_text(before):
            continue
        if claims.pair(term.label, place.pair) and term.text:
            claims.repeat(term.text, term.text.text)


def _is_at(text: Text, left: float) -> bool:
    return is_text(text, USUAL) and starts_at(text, left)


def _get_text(term: Term | None) -> str | None:
    """Returns the text, which is empty if there is only a label."""
    if term is None:
        return None
    return term.text.text if term.text else ""


def _claim_label(claims: Claims, place: Place, label: Text, seller: str) -> bool:
    if place.pair is labels.CUSTOMER_NUMBER:
        return _claim_customer(claims, label, seller)
    return claims.pair(label, place.pair)


def _claim_customer(claims: Claims, printed: Text, seller: str) -> bool:
    """Claims a label such as "Walrus number/Walrus ID", in which the name is that of the seller."""
    match = CUSTOMER_LABEL.fullmatch(printed.text)
    first = printed.search("^[^/]+")
    if match is None or first is None:
        return False
    brand = match["brand"]
    is_named = brand != NO_BRAND
    if is_named and brand.casefold() not in seller.casefold():
        return False
    name = first.search(f"^{re.escape(brand)} ")
    if name is None and is_named:
        return False
    word = first.leave_out(name) if name else first
    rest = printed.leave_out(word)
    is_label = claims.label(word, labels.CUSTOMER_NUMBER.first)
    return is_label and claims.repeat(rest, rest.text)


def _check_dates(claims: Claims) -> None:
    """Warns if the payment is due before the invoice, or if the period ends before it starts."""
    page = claims.document.pages[0]
    # These are the first three places.
    terms = [find_term(page, place) for place in FIRST_PLACES[:3]]
    period, issued, due = map(_list_days, terms)
    orders = (
        (period[:1], period[1:], "The period ends"),
        (issued, due, "The payment is due"),
    )
    for before, after, name in orders:
        # Dates with the year first are in their order as texts too.
        if before and after and after < before:
            message = f"{name} on {after[0]}, which is before {before[0]}."
            claims.document.warn("contradictory_dates", message, 1)


def _list_days(term: Term | None) -> list[str]:
    text = _get_text(term) or ""
    return [word for word in text.split() if re.search("[0-9]", word)]


def _read_term(claims: Claims, name: str, text: Text) -> None:
    if name == "period":
        _read_period(claims, text)
    elif name == "payment_method":
        _read_method(claims, text)
    elif name.endswith("_date"):
        _read_day(claims, name, text)
    else:
        _read_code(claims, name, text)


def _read_code(claims: Claims, name: str, text: Text) -> None:
    code = claims.document.data.read(name, text, convert=parse_code)
    if code:
        role = name.replace("_", " ")
        warn_about_form(claims.document, text, f"the {role}", USUAL_CODE)
    if name == "billing_id":
        claims.billing_id = code


def _read_day(claims: Claims, name: str, text: Text) -> None:
    day = claims.document.data.read(name, text, convert=parse_date)
    if name == "issue_date":
        claims.issue_date = day


def _read_period(claims: Claims, text: Text) -> None:
    start, end = text.search(r"^\S+"), text.search(r"\S+$")
    if start is None or end is None:
        return
    if claims.repeat(text.leave_out(start).leave_out(end), "-"):
        first = claims.document.data.read("period_start", start, convert=parse_date)
        last = claims.document.data.read("period_end", end, convert=parse_date)
        # Another check warns if it ends before it starts, which then says nothing about the items.
        if first and last and first <= last:
            claims.period = (first, last)


def _read_method(claims: Claims, text: Text) -> None:
    # Any word can stand here, so a label of the layout is no way of payment.
    if any(text.find_words(label, any_case=True) for label in labels.LABELS):
        return
    if claims.document.data.read("payment_method", text, convert=parse_method):
        claims.texts.note_letters(text)
        labels.STATUS.warn_about_method(claims.document, text)
