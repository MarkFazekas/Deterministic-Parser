"""Understands the totals below the table. The sums show whether the columns are what their headers say."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billingo.geometry import are_different
from deterministic_parser.schemas.sums import MISTAKE, PERCENT, ZERO

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from decimal import Decimal

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.billingo.geometry import Lines
    from deterministic_parser.schemas.invoice.billingo.reader import Reader
    from deterministic_parser.schemas.sums import Mismatch

    # A rate or the code of an exemption. Only one of them is there.
    type Key = tuple[Decimal | None, str | None]

# The rate or the code at the start of its label.
RATE_NAME = r"^(?:[0-9]+(?:,[0-9]+)? ?%|[^\W\d_]+)(?=\s)"


class Total(NamedTuple):
    """A label with its amount."""

    label: Text
    amount: Text


class ItemNumbers(NamedTuple):
    """The numbers of a row. A code has no rate."""

    quantity: Decimal
    unit_price: Decimal
    net: Decimal
    rate: Decimal | None
    code: str | None
    gross: Decimal

    @property
    def key(self) -> Key:
        """The rate or the code."""
        return self.rate, self.code

    @property
    def factor(self) -> Decimal:
        """The part of the net price that the VAT is."""
        return (self.rate or ZERO) * PERCENT


class RateNumbers(NamedTuple):
    """The VAT of a rate or of a code."""

    key: Key
    vat: Decimal

    @property
    def name(self) -> str:
        """The code, or the rate in percent."""
        rate, code = self.key
        return code or f"{rate} %"


class Numbers(NamedTuple):
    """All numbers of a document."""

    items: Sequence[ItemNumbers]
    net: Decimal
    rates: Sequence[RateNumbers]
    total: Decimal

    @property
    def has_all_rates(self) -> bool:
        """Tells whether every rate and every code of the items has one line, and no other one is there."""
        wanted = {row.key for row in self.items}
        found = {line.key for line in self.rates}
        return found == wanted and len(self.rates) == len(wanted)


class Closing[Item](NamedTuple):
    """The rows and the totals, whose amounts are understood."""

    items: Sequence[Item | None]
    numbers: Numbers | None
    mismatches: Sequence[Mismatch]

    def is_proven(self, headers: Lines, ends: Lines) -> bool:
        """Tells whether the sums prove the columns and totals, so that labels in an unknown language are certain.

        The ends are the labels of the net total and the total.
        """
        numbers = self.numbers
        if numbers is None or not numbers.has_all_rates:
            return False
        # But for a rounding.
        agrees = all(code != MISTAKE for code, _ in self.mismatches)
        # Zero times anything is zero, so rows without a price prove nothing.
        has_price = any(row.net for row in numbers.items)
        return agrees and has_price and are_different(headers) and are_different(ends)


def split_rate(label: Text) -> tuple[Text | None, Text]:
    """Splits the label of the VAT into the rate or the code, and the words behind it."""
    name = label.search(RATE_NAME)
    return name, label.leave_out(name) if name else label


def collect_numbers(
    items: Sequence[ItemNumbers],
    lines: Sequence[Total],
    total: Decimal,
    parse_total: Callable[[str], Decimal | None],
    parse_name: Callable[[str], Key],
) -> Numbers | None:
    """Collects the numbers of the rows and of the lines above the total, or nothing if one is not understood."""
    parsed = [parse_total(line.amount.text) for line in lines]
    amounts = [amount for amount in parsed if amount is not None]
    if len(amounts) < len(parsed):
        return None
    net, *vats = amounts
    names = [_find_name(line) for line in lines[1:]]
    keys = map(parse_name, names)
    rates = list(map(RateNumbers, keys, vats, strict=True))
    return Numbers(items, net, rates, total)


def read_headers(reader: Reader, headers: Lines, columns: Sequence[Label]) -> None:
    """Reads the headers of the columns, and those that the other pages repeat."""
    first, *others = headers
    for cell, label in zip(first.cells, columns, strict=True):
        reader.claim(cell, label)
    for header in others:
        reader.repeat([first], [header])


def read_rates(reader: Reader, lines: Sequence[Total], numbers: Numbers | None, label: Label) -> None:
    """Reads one line for each rate and each code of the items, or nothing if one is missing or there is another."""
    if numbers is None:
        return
    if numbers.has_all_rates:
        for line, rate in zip(lines, numbers.rates, strict=True):
            _read_rate(reader, line, rate, label)
    elif not lines:
        reader.document.warn("part_missing", "The document does not say how much VAT each rate gives.")


def _find_name(line: Total) -> str:
    name, _ = split_rate(line.label)
    return name.text if name else ""


def _read_rate(reader: Reader, line: Total, numbers: RateNumbers, label: Label) -> None:
    name, words = split_rate(line.label)
    if name is None or not reader.claim(words, label):
        return
    rate, code = numbers.key
    fields = reader.document.data.add_row("vat_rates")
    if rate is None:
        fields.read("name", name, convert=lambda _: code)
    else:
        fields.read("rate", name, convert=lambda _: rate)
    fields.read("vat", line.amount, convert=lambda _: numbers.vat)
