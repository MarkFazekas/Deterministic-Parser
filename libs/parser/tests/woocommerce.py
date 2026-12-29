"""Reads made-up invoices for the tests of Invoice / WooCommerce."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from deterministic_parser import DEFAULT_LIMITS, SHIPPED_LIBRARY, Complete, Incomplete, serialize_result
from deterministic_parser.engine import read_pdf
from made_shops import MadeItem, MadeShop, make_shop

if TYPE_CHECKING:
    from deterministic_parser import ParseResult

PLAIN = MadeShop()
# The subtotal and the total.
AMOUNT = "1290.50 \N{EURO SIGN}"
# spell-checker:disable -- the labels are in German
# The labels of the template and of the totals in another language, and the month too. The first two labels stay.
MARCH = "M\N{LATIN SMALL LETTER A WITH DIAERESIS}rz"
MIXED = replace(
    PLAIN,
    title="RECHNUNG",
    details=(
        ("Invoice Number:", ("MT70031",)),
        ("Invoice Date:", (f"{MARCH} 3, 2031",)),
        ("Bestellnummer:", ("7031",)),
        ("Bestelldatum:", (f"{MARCH} 2, 2031",)),
        ("Zahlungsart:", ("Nachnahme",)),
    ),
    headers=("Produkt", "Anzahl", "Zeilenpreis"),
    totals=(("Zwischensumme", AMOUNT), ("Gesamtsumme", AMOUNT)),
)
# spell-checker:enable


def vary(shop: MadeShop = PLAIN, /, **changes: Any) -> MadeShop:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of an invoice."""
    return replace(shop, **changes)


def with_values(shop: MadeShop, *texts: str) -> MadeShop:
    """Changes the first values, and keeps the labels."""
    details = list(shop.details)
    for place, text in enumerate(texts):
        details[place] = (details[place][0], (text,))
    return replace(shop, details=tuple(details))


def with_detail(place: int, label: str, *lines: str, shop: MadeShop = PLAIN) -> MadeShop:
    """Changes one of the details."""
    details = list(shop.details)
    details[place] = (label, lines)
    return replace(shop, details=tuple(details))


def drop_detail(shop: MadeShop, place: int) -> MadeShop:
    details = list(shop.details)
    details.pop(place)
    return replace(shop, details=tuple(details))


def with_value(place: int, *lines: str) -> MadeShop:
    """Changes the value of one of the details."""
    return with_detail(place, PLAIN.details[place][0], *lines)


def with_item(*names: str, quantity: str = "2", amount: str = AMOUNT) -> MadeShop:
    """Makes an invoice with one item."""
    item = MadeItem(names=names, quantity=quantity, amount=amount)
    return vary(items=(item,))


def with_items(items: tuple[MadeItem, ...], amount: str) -> MadeShop:
    """Prints some items, and an amount as the subtotal and as the total."""
    totals = (("Subtotal", amount), ("Total", amount))
    return replace(PLAIN, items=items, totals=totals)


def with_amounts(amount: str) -> MadeShop:
    """Prints the same amount everywhere."""
    item = MadeItem(names=("Clay",), quantity="2", amount=amount)
    return with_items((item,), amount)


def parse(shop: MadeShop) -> ParseResult:
    """Reads an invoice in this process, because starting one for each takes most of the time."""
    return read_pdf(make_shop(shop), SHIPPED_LIBRARY, DEFAULT_LIMITS)


def read_complete(shop: MadeShop) -> Complete:
    answer = parse(shop)

    assert isinstance(answer, Complete), serialize_result(answer)
    return answer


def read_fields(shop: MadeShop) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(shop).data.model_dump(mode="json", exclude_none=True)


def list_warnings(shop: MadeShop) -> list[tuple[str, str | None]]:
    return [(warning.code, warning.text) for warning in read_complete(shop).warnings]


def is_complete(shop: MadeShop) -> bool:
    return isinstance(parse(shop), Complete)


def is_left(text: str, shop: MadeShop) -> bool:
    """Tells whether a text is in the leftovers, maybe with others."""
    answer = parse(shop)

    assert isinstance(answer, Incomplete), serialize_result(answer)
    return any(text in leftover.text for leftover in answer.leftovers)
