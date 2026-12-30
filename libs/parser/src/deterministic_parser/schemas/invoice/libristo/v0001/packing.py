"""Finds and reads the line above the table, which is for those who pack the goods."""

import re
from itertools import accumulate
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.libristo.v0001.frame import (
    LARGE,
    LEFT,
    ends_at,
    is_at_height,
    is_between,
    is_text,
    starts_at,
)
from deterministic_parser.schemas.invoice.libristo.v0001.labels import STATUS, has_clear_label
from deterministic_parser.schemas.invoice.libristo.v0001.values import QUANTITY, parse_quantity

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.libristo.v0001.claims import Claims

# What stands before the number of goods, in every language.
SIGN = "^__:"
FORM = f"{SIGN}{QUANTITY}(?: / .+)?"
COUNT = f"(?<=^__:){QUANTITY}(?= /|$)"
SLASH = "(?<=[0-9] )/(?= )"
PACKING_CODE = "(?<=[0-9] / ).+$"
CARRIER_CODE = "^[0-9A-Z]+(?:-[0-9A-Z]+)*(?= / )"
ORDER_SIGN = "(?<= )/(?= )"
# The space between the code and the recipient.
GAP = (9, 11.5)
NEXT_LINE = (10, 12)
CARRIER_RIGHT = 435.2
TO_CARRIER = (1.5, 3.5)


class Packing(NamedTuple):
    """The three texts of the line."""

    goods: Text
    # It can go on on the next lines.
    recipient: Sequence[Text]
    carrier: Text | None


def find_packing(page: Text) -> Packing | None:
    """Finds the line by the sign at its start."""
    cells = page.cells
    starts = [cell for cell in cells if starts_at(cell, LEFT, LARGE)]
    goods = next((cell for cell in starts if cell.search(SIGN)), None)
    if goods is None:
        return None
    recipient = [cell for cell in cells if _is_recipient(goods, cell)]
    if recipient:
        recipient += _find_next_lines(goods, starts)
    for carrier in cells:
        is_below = is_between(carrier.top - goods.top, TO_CARRIER)
        if is_below and ends_at(carrier, CARRIER_RIGHT, LARGE):
            return Packing(goods, recipient, carrier)
    return Packing(goods, recipient, None)


def _is_recipient(goods: Text, cell: Text) -> bool:
    if not is_text(cell, LARGE) or cell.search("^/ ") is None:
        return False
    is_beside = is_between(cell.left - goods.right, GAP)
    return is_beside and is_at_height(cell, goods.top)


def _find_next_lines(above: Text, starts: Iterable[Text]) -> Iterator[Text]:
    for cell in starts:
        if is_between(cell.top - above.top, NEXT_LINE):
            yield cell
            above = cell


def read_packing(claims: Claims, packing: Packing) -> None:
    """Reads all of it."""
    goods = packing.goods
    if re.fullmatch(FORM, goods.text):
        claims.fix(goods.search(SIGN), goods.search(SLASH))
        count = goods.search(COUNT)
        if count and claims.read("goods_count", count, convert=parse_quantity):
            claims.goods_count = parse_quantity(count.text)
        code = goods.search(PACKING_CODE)
        if code and not has_clear_label(code) and not code.search(":"):
            claims.read("packing_code", code)
            STATUS.warn_about_sentences(claims.document, [code])
    _read_recipient(claims, packing.recipient)
    if packing.carrier:
        _read_carrier(claims, packing.carrier)


def _read_recipient(claims: Claims, lines: Sequence[Text]) -> None:
    """Reads the name, with which the delivery address starts. Another one is a warning, but only on one line."""
    if not lines:
        return
    first, *others = lines
    name = first.search("(?<=^/ ).+$")
    if name is None:
        return
    printed = _squash(*(line.text for line in (name, *others)))
    address = str(claims.found.get("delivery", "")).splitlines()
    # A name can go on on the next line, but it ends where a line ends.
    is_same = printed in accumulate(map(_squash, address))
    if others and not is_same:
        return
    claims.fix(first.search("^/"))
    claims.read_block("recipient", (name, *others))
    if not is_same:
        message = f'The recipient "{name.text}" is not the one with whom the delivery address starts.'
        claims.document.warn("contradictory_name", message, name)


def _read_carrier(claims: Claims, line: Text) -> None:
    """Reads the code of the carrier, if there is one, and claims the number of the order if it is that at the top."""
    code = line.search(CARRIER_CODE)
    number = line.search(f"{ORDER_SIGN} (.+)$") if code else line
    expected = claims.found.get("order_number") or claims.found.get("number")
    if number is None or expected is None:
        return
    sign = number.search("^/")
    number = number.leave_out(sign) if sign else number
    # An invoice has a space before the last three signs.
    spaced = re.sub("(?=.{3}$)", " ", str(expected))
    if number.text in {expected, spaced}:
        claims.fix(sign, number)
        if code:
            claims.read("carrier_code", code)


def _squash(*texts: str) -> str:
    return "".join("".join(texts).split())
