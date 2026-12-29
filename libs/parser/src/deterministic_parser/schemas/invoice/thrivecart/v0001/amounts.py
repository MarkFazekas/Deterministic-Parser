"""Understands the amounts of the layout, such as `€1,462.89` and `KWD 18.255`."""

import re
from decimal import Decimal
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES, can_stand_for, count_usual_decimals
from deterministic_parser.schemas.money import SIGN
from deterministic_parser.schemas.sums import ZERO, ItemAmounts, Sums, compare, count_decimals

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from deterministic_parser.schemas.sums import Mismatch

    Amounts = Mapping[str, Decimal]

# Thousands are always separated.
NUMBER = "(?:0|[1-9][0-9]{0,2}(?:,[0-9]{3})*)(?:[.][0-9]+)?"
# A sign, or the code of a currency that has none.
AMOUNT = f"(?P<printed>[A-Z]{{0,2}}{SIGN}|[A-Z]{{3}} )(?P<number>{NUMBER})"
# At the end of a line, behind a label that can be as near as a word.
LAST_AMOUNT = rf"(?<=\s){AMOUNT}$"


class Currency(NamedTuple):
    """The currency of the invoice, and what stands in front of each number."""

    code: str
    printed: str

    def parse(self, text: str) -> Decimal | None:
        """Understands an amount, which always has the decimals of the currency."""
        match = re.fullmatch(AMOUNT, text)
        if match is None or match["printed"] != self.printed:
            return None
        number = match["number"].replace(",", "")
        amount = Decimal(number)
        has_all_decimals = count_decimals(amount) == count_usual_decimals(self.code)
        return amount if has_all_decimals else None


def find_currency(code: str, amount: str) -> Currency | None:
    """Finds the currency by its code and by an amount, whose sign must fit."""
    match = re.fullmatch(AMOUNT, amount)
    if match is None or code not in CODES:
        return None
    printed = match["printed"]
    is_clear = can_stand_for(printed.strip(), code)
    return Currency(code, printed) if is_clear else None


def find_mistakes(items: Sequence[Decimal], amounts: Amounts, decimals: int) -> Iterator[Mismatch]:
    """Describes what does not add up. Later payments do not count."""
    total, headline = amounts["total"], amounts["headline_total"]
    yield from compare(("The total at the top is", headline), ("the total of the table is", total), decimals)
    rows = dict(amounts)
    # Without tax, there is only the total.
    rows.setdefault("subtotal", sum(items, ZERO))
    paid_now = [ItemAmounts(None, None, amount) for amount in items]
    yield from Sums(paid_now, total, decimals).find_mistakes(rows)
