"""Reads the VAT of each rate, which stands below the sums."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.szamlazz_hu.v0001 import labels
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.amounts import parse_rate
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import fits
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.sum_check import are_rates_complete

if TYPE_CHECKING:
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.reader import Reader
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.sum_check import Numbers
    from deterministic_parser.schemas.invoice.szamlazz_hu.v0001.totals import RateLine, Totals


def read_rates(reader: Reader, totals: Totals, numbers: Numbers) -> None:
    """Reads one line for each rate and each code of the items, or nothing if a line is missing or there is another."""
    if are_rates_complete(numbers):
        for rate in totals.rates:
            _read_rate(reader, rate, totals)
    elif not totals.rates:
        reader.document.warn("part_missing", "The document does not say how much VAT each rate gives.")


def _read_rate(reader: Reader, line: RateLine, totals: Totals) -> None:
    """Reads the VAT of a rate. The name of a code is data, because the layout says nothing else about the code."""
    percentage = line.percentage
    if percentage and not reader.claim(line.words, labels.RATE_LINE):
        return
    if not percentage and _is_other_text(line.label.text):
        return
    fields = reader.document.data.add_row("vat_rates")
    if percentage:
        fields.read("rate", percentage, convert=parse_rate)
    else:
        fields.read("name", line.label, convert=_leave_out_colon)
    fields.read("vat", line.amount, convert=totals.money.parse)


def _is_other_text(name: str) -> bool:
    """Tells whether a text has a second colon or a digit, or is another label. No meaning of a code does."""
    is_label = any(label.is_known(name) for label in labels.LABELS)
    return is_label or not fits("[^:0-9]+:", name)


def _leave_out_colon(name: str) -> str:
    return name.removesuffix(":")
