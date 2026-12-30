"""Reads what stands at the bottom of each page: a sentence, and how to reach the seller."""

import re
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.libristo.v0001.frame import CONTACT, find_right, find_thanks
from deterministic_parser.schemas.invoice.libristo.v0001.labels import THANKS

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims

RIGHT = 538.25
TOP = 781.2
# No text has two of these forms, so they tell what it is.
FORMS: Mapping[str, str] = MappingProxyType(
    {
        "seller_email": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}",
        "seller_phone": r"\+[0-9]{1,3}(?: [0-9]{1,4}){2,}",
        "seller_website": r"www(?:\.[\w-]+)+\.[a-z]{2,}",
    }
)


def read_feet(claims: Claims, pages: Sequence[Text]) -> None:
    """Reads the bottom of the first page, and claims the same text on the others."""
    for sentence in map(find_thanks, pages):
        claims.label(sentence, THANKS)
    contacts = [find_right(page.cells, RIGHT, TOP, CONTACT) for page in pages]
    first, *others = contacts
    if first:
        _read_contact(claims, first)
        claims.fix(*_find_same(first, others))


def _find_same(first: Text, others: Iterable[Text | None]) -> Iterator[Text]:
    """Finds the same words on other pages."""
    for other in filter(None, others):
        if other.text == first.text:
            yield other


def _read_contact(claims: Claims, line: Text) -> None:
    for part in _split(line):
        name = _find_name(part.text)
        if part.text == "|":
            claims.fix(part)
        elif name and name not in claims.found:
            claims.read(name, part)


def _find_name(text: str) -> str | None:
    for name, form in FORMS.items():
        if re.fullmatch(form, text):
            return name
    return None


def _split(line: Text) -> Iterator[Text]:
    """Splits a line at its bars, which are parts too."""
    rest = line
    while rest:
        part = rest.search(r"^(?:\||[^|]*[^|\s])")
        if part is None:
            return
        yield part
        rest = rest.leave_out(part)
