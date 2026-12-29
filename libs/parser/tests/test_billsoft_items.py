"""Tests of Invoice / Billsoft: the classification at the end of a description, and quantities without a unit."""

from typing import TYPE_CHECKING, Any

import pytest
from billsoft import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    find_messages,
    list_warnings,
    pick,
    read_complete,
    read_fields,
    vary,
    with_one_item,
)

if TYPE_CHECKING:
    from made_billsoft import Lines, MadeInvoice

POSSIBLE = "labelled_line_in_text"
BY_ORDER = "quantity_by_order"
WITHOUT_UNIT = "3.00|0 %|100.00|300|20 %|60|360 Ft"


def with_names(invoice: MadeInvoice, *names: Lines) -> MadeInvoice:
    """Changes the lines of the first descriptions."""
    pairs = zip(invoice.items, names, strict=False)
    items = [item._replace(names=lines) for item, lines in pairs]
    others = invoice.items[len(items) :]
    return vary(invoice, items=(*items, *others))


def read_first(invoice: MadeInvoice) -> list[Any]:
    """Returns the name and the classification of the first item."""
    return pick(read_fields(invoice)["items"][0], "name", "classification")


@pytest.mark.parametrize(
    ("invoice", "lines"),
    [
        (PLAIN, ("Enamel kettle (Goods / service:", "00.73.11)")),
        (PLAIN, ("Enamel kettle", "(Goods / service: 00.73.11)")),
        (PLAIN, ("Enamel kettle (Goods /", "service: 00.73.11)")),
        (FOREIGN, ("Enamel kettle (Ware:", "00.73.11)")),
        (FOREIGN, ("Enamel kettle", "(Ware: 00.73.11)")),
        (FOREIGN, ("Enamel kettle (Type of", "ware: 00.73.11)")),
    ],
)
def test_classification_on_two_lines(invoice: MadeInvoice, lines: Lines) -> None:
    changed = with_names(invoice, lines)

    assert read_first(changed) == ["Enamel kettle", "00.73.11"]
    assert not list_warnings(changed)


@pytest.mark.parametrize("code", ["8471", "8471.30", "A-17"])
def test_other_code_with_a_label_of_a_certain_one(code: str) -> None:
    changed = with_names(FOREIGN, (f"Enamel kettle (Ware: {code})",), ("Old spout (Ware: 00.73.11)",))

    assert read_first(changed) == ["Enamel kettle", code]
    assert list_warnings(changed) == ["unusual_number"]


@pytest.mark.parametrize("bracket", ["(Ware: 8471)", "(Ware: 84 71)", "(Ware 2: 00.73.11)"])
def test_brackets_that_may_be_a_classification(bracket: str) -> None:
    """Without a certain code behind the same label, nobody can tell. So the text stays in the name."""
    name = f"Enamel kettle {bracket}"
    changed = with_names(FOREIGN, (name,))

    assert read_first(changed) == [name, None]
    assert bracket in find_messages(read_complete(changed), POSSIBLE)


@pytest.mark.parametrize(
    ("bracket", "warnings"),
    [("(Goods / service: 84 71)", [POSSIBLE]), ("(Size: 3)", [])],
)
def test_brackets_with_known_labels(bracket: str, warnings: list[str]) -> None:
    name = f"Enamel kettle {bracket}"
    changed = with_names(PLAIN, (name,))

    assert read_first(changed) == [name, None]
    assert list_warnings(changed) == warnings


@BOTH
def test_brackets_without_a_label(invoice: MadeInvoice) -> None:
    assert not list_warnings(with_names(invoice, ("Enamel kettle (blue, 3 l)",)))


def test_quantity_without_a_unit() -> None:
    """Quantity and unit price can be swapped in the product, so only a unit tells them apart."""
    assert not list_warnings(with_one_item(PLAIN, WITHOUT_UNIT))
    assert list_warnings(with_one_item(FOREIGN, WITHOUT_UNIT)) == [BY_ORDER]


def test_one_unit_is_enough() -> None:
    kettle, spout = FOREIGN.items
    without = kettle._replace(cells=change(kettle.cells, {0: "3.00"}))

    assert not list_warnings(vary(FOREIGN, items=(without, spout)))
