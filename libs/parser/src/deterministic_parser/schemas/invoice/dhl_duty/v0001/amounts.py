"""Finds and reads the amounts outside the tables, some of which the page prints twice."""

from types import MappingProxyType
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.dhl_duty.v0001 import labels
from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import split_end, squash
from deterministic_parser.schemas.invoice.dhl_duty.v0001.values import parse_amount, parse_currency
from deterministic_parser.schemas.sums import compare

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping
    from decimal import Decimal

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.claims import Claims, Titled
    from deterministic_parser.schemas.invoice.dhl_duty.v0001.places import Sheet

DECIMALS = 2
CURRENCY_BEHIND = "(?<= )[A-Z]{3}$"
TOTALS = ("net_total", "vat_total", "gross_total")
PUBLIC = ("duty", "import_vat", "waybill_charge", "public_charges_total")
BARCODE = "amount_barcode"


class Repeated(NamedTuple):
    """An amount that the page prints again: the words for it, and the name of the first one with its words."""

    words: str
    first: str
    first_words: str


REPEATED: Mapping[str, Repeated] = MappingProxyType(
    {
        "breakdown_vat": Repeated("the VAT breakdown says", "vat_total", "The VAT of the items is"),
        "own_total": Repeated("the public charges notice says", "gross_total", "The gross total of the items is"),
        "charges_total": Repeated("the public charges notice says", "total", "The amount payable is"),
        BARCODE: Repeated("the text of the barcode says", "total", "The amount payable is"),
    }
)
ADDED = (*TOTALS, *PUBLIC, "total")
NAMES = (*ADDED, *REPEATED)
TITLES = ("public_charges", "charge", "charge_amount")


class Amounts(NamedTuple):
    """The amounts by their names, and the labels with something behind them."""

    texts: Mapping[str, Text]
    numbers: Mapping[str, Decimal]
    duty: Titled | None
    import_vat: Titled | None
    payable: Titled | None

    @property
    def can_be_added(self) -> bool:
        """Tells whether every amount is known that is a part of a sum."""
        return self.numbers.keys() >= set(ADDED)

    @property
    def are_all(self) -> bool:
        """Tells whether those that are printed again are known too."""
        return self.numbers.keys() == set(NAMES)

    def list_labels(self) -> Iterator[Text]:
        """Lists the labels without what stands behind them."""
        split = (self.duty, self.import_vat, self.payable)
        yield from (titled.label for titled in split if titled)


def find_amounts(sheet: Sheet) -> Amounts:
    """Finds all amounts, before anything is claimed."""
    found = {name: sheet.find(name) for name in NAMES}
    texts = {name: text for name, text in found.items() if text}
    duty = split_end(sheet.find("duty label"))
    import_vat = split_end(sheet.find("import_vat label"))
    payable = split_end(sheet.find("total label"), CURRENCY_BEHIND)
    return Amounts(texts, _parse_all(texts), duty, import_vat, payable)


def read_amounts(claims: Claims, amounts: Amounts) -> None:
    """Reads each amount whose label is the right one, and compares those that are printed again."""
    if claims.label_at("totals"):
        for total in TOTALS:
            _read(claims, amounts, total)
    _read_public_charges(claims, amounts)
    _read_payable(claims, amounts)
    for name in REPEATED:
        if name == BARCODE or claims.label_at(name):
            _repeat(claims, amounts, name)


def _read_public_charges(claims: Claims, amounts: Amounts) -> None:
    for title in TITLES:
        claims.label_at(title)
    if _read_name(claims, amounts.duty, labels.DUTY):
        _read(claims, amounts, "duty")
    if _read_name(claims, amounts.import_vat, labels.IMPORT_VAT):
        _read(claims, amounts, "import_vat")
    claims.repeat(claims.sheet.find("waybill_charge label"), "waybill_number")
    _read(claims, amounts, "waybill_charge")
    if claims.label_at("public_charges_total"):
        _read(claims, amounts, "public_charges_total")


def _read_name(claims: Claims, name: Titled | None, label: Label) -> bool:
    """Claims the name of a charge, which ends with the identification number, and tells whether it is the right one."""
    is_known = name is not None and claims.label(name.label, label)
    if name and is_known:
        claims.repeat(name.rest, "identification_number")
    return is_known


def _read_payable(claims: Claims, amounts: Amounts) -> None:
    payable = amounts.payable
    if payable and claims.label(payable.label, labels.AMOUNT_PAYABLE):
        claims.read("currency", payable.rest, convert=parse_currency)
        _read(claims, amounts, "total")


def _repeat(claims: Claims, amounts: Amounts, name: str) -> None:
    """Claims an amount that is printed again. If it is not the same, it stays a leftover, with a warning."""
    repeated = REPEATED[name]
    again = amounts.numbers.get(name)
    number = amounts.numbers.get(repeated.first)
    if number is None:
        return
    text = amounts.texts.get(name)
    if text is None:
        message = f"{repeated.first_words} {number}, but the page does not print it again at its usual place."
        claims.document.warn("part_missing", message)
    if text is None or again is None:
        return
    if again == number:
        claims.document.fixed_text(text, text.text)
    first = (repeated.first_words, number)
    for code, message in compare(first, (repeated.words, again), DECIMALS):
        claims.document.warn(code, message, text)


def _read(claims: Claims, amounts: Amounts, name: str) -> None:
    claims.read(name, amounts.texts.get(name), convert=parse_amount)


def _parse_all(texts: Mapping[str, Text]) -> Mapping[str, Decimal]:
    numbers: dict[str, Decimal] = {}
    for name, text in texts.items():
        number = _parse(name, text)
        if number is not None:
            numbers[name] = number
    return numbers


def _parse(name: str, text: Text) -> Decimal | None:
    """Understands an amount, or the text of a barcode such as "* 1 , 2 4 9 . 5 0 *"."""
    if name != BARCODE:
        return parse_amount(text.text)
    printed = squash(text.text)
    is_barcode = printed.startswith("*") and printed.endswith("*")
    return parse_amount(printed.strip("*")) if is_barcode else None
