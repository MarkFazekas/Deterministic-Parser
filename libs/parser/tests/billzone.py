"""Reads made-up documents for the tests of Invoice / billzone."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from deterministic_parser.schemas.invoice.billzone.v0001.labels import PAIRS
from made_billzone import FOREIGN, STAKE, WORDS, MadeInvoice, MadeRow, make_invoice

if TYPE_CHECKING:
    from made_billzone import Lines, Words

PLAIN = MadeInvoice()
GNOME = MadeRow()
FOREIGN_WORDS: Words = MappingProxyType(
    {
        # Only the second wording changes.
        name: (words[0], FOREIGN[name])
        for name, words in WORDS.items()
    }
)


def vary(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain document."""
    return replace(PLAIN, **changes)


def vary_row(**changes: Any) -> MadeInvoice:  # noqa: ANN401 -- the fields have different types
    """Changes some cells of the first row."""
    return vary(rows=(replace(GNOME, **changes), STAKE))


def change(printed: Lines, place: int, text: str) -> Lines:
    """Changes one of several texts."""
    texts = list(printed)
    texts[place] = text
    return tuple(texts)


def read_complete(invoice: MadeInvoice) -> Complete:
    return parse_as(Complete, make_invoice(invoice), SHIPPED_LIBRARY)


def read_fields(invoice: MadeInvoice) -> dict[str, Any]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(invoice).data.model_dump(mode="json", exclude_none=True)


def list_warnings(invoice: MadeInvoice) -> list[str]:
    return [warning.code for warning in read_complete(invoice).warnings]


def list_leftovers(invoice: MadeInvoice) -> list[str]:
    answer = parse_as(Incomplete, make_invoice(invoice), SHIPPED_LIBRARY)
    return [leftover.text for leftover in answer.leftovers]


def make_single(numbers: Lines, rate: Lines, currency: str = "HUF") -> MadeInvoice:
    """Makes a document with one item, whose rate has the same sums as the document."""
    _, *sums = rate
    total = f"{sums[-1]} {currency}"
    invoice = vary(sums=tuple(sums), total=total, currency=currency)
    return replace(invoice, rows=(MadeRow(numbers=numbers),), rates=(rate,))


def add_text(place: tuple[float, float], text: str, size: float = 7) -> MadeInvoice:
    """Adds a stray text to the plain document."""
    return vary(extra=((1, *place, text, size),))


def change_cell(place: int, text: str) -> MadeInvoice:
    """Changes one of the numbers in the first row."""
    return vary_row(numbers=change(GNOME.numbers, place, text))


def has_leftover(invoice: MadeInvoice, text: str) -> bool:
    """Tells whether a text is a leftover, or a part of one."""
    return any(text in leftover for leftover in list_leftovers(invoice))


def list_known() -> dict[str, str]:
    """Lists a second wording from the `.po` files for each label, if the font of the tests has all its letters."""
    labels = [pair.second for pair in PAIRS]
    known = {}
    for name, (_, second) in WORDS.items():
        label = next(label for label in labels if label.resembles(second))
        last = label.wordings[-1].removeprefix("/ ")
        encoded = last.encode("cp1252", "ignore")
        if encoded.decode("cp1252") == last:
            known[name] = last
    return known
