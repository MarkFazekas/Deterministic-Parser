"""Tests of Invoice / Yettel: the tables of the phone numbers."""

import pytest
from made_yettel_amounts import FOG_HORN, MadeGroup
from made_yettel_pages import MadeBill, Stray
from yettel import (
    BOTH,
    FOREIGN,
    PLAIN,
    edit,
    list_items,
    list_leftovers,
    list_warnings,
    read_fields,
    read_incomplete,
    vary,
    with_items,
    with_one_item,
    with_stray,
)

FIRST, SECOND = PLAIN.phones


def test_items() -> None:
    signal, horn, chart = list_items(PLAIN)

    assert signal == {
        "name": "Lantern signal for a small\nharbour 25 GB",
        "classification": "CPA 00.41.10",
        "period": "02.05. - 02.11.",
        "quantity": "7",
        "month_days": 28,
        "unit": "day",
        "unit_price": "8130.00",
        "vat_rate": "20",
        "net": "2032.50",
        "vat": "406.50",
        "gross": "2439.00",
    }
    assert horn["classification"] == signal["classification"]
    assert (chart["classification"], chart["calls"]) == ("CPA 00.41.25", 14)


@BOTH
def test_group_without_fees(bill: MadeBill) -> None:
    group = read_fields(bill)["phone_numbers"][1]["groups"][1]

    assert group == {"name": "Per call", "items": []}


def test_table_without_groups() -> None:
    phone = SECOND._replace(groups=(MadeGroup("", (FOG_HORN,)),))
    bill = vary(PLAIN, phones=(phone,))

    printed = read_fields(bill)["phone_numbers"][0]
    assert "name" not in printed["groups"][0]
    assert list_items(bill)[0]["name"] == "Fog horn"
    assert list_warnings(bill) == ["group_missing"]


@pytest.mark.parametrize("lines", range(1, 6))
@BOTH
def test_name_on_several_lines(bill: MadeBill, lines: int) -> None:
    """A name has the letters of an item on every line, and the next group has those of the header."""
    names = tuple(f"Signal of the old and very bright {number}" for number in range(lines))
    group = MadeGroup("Every month", (FOG_HORN._replace(names=names),))
    phone = FIRST._replace(groups=(group, FIRST.groups[1]))

    first = list_items(vary(bill, phones=(phone,)))[0]
    assert first["name"] == "\n".join(names)


@pytest.mark.parametrize("width", [1, 9, 17, 25, 33])
def test_name_that_breaks_anywhere(width: int) -> None:
    """Whether the next word would have fitted does not matter, so a narrower column loses no line."""
    names = ("i" * width, "Fog horn with nine or more quite", "ordinary words in one name")
    bill = with_items(PLAIN, FOG_HORN._replace(names=names))

    assert list_items(bill)[0]["name"] == "\n".join(names)


def test_letters_that_tell_nothing() -> None:
    """If items and groups have the same letters, a line below an item can be either."""
    assert "Fog horn" in list_leftovers(vary(PLAIN, has_one_font=True))


IN_ANY_LANGUAGE = (
    ("Fog horn", ""),
    ("month", ""),
    ("month", "7"),
    ("1", ""),
    ("1", "1 000"),
    ("615,75", ""),
    ("615,75", "615,7"),
    ("615,75", "615.75"),
    ("615,75", "Ft 615,75"),
    ("123,15", ""),
    ("738,90", "738,90 7"),
    ("02.01. - 02.28.", "02.30. - 02.31."),
    ("02.01. - 02.28.", "02.01."),
    ("14", "Paid"),
    ("07/28", "29/28"),
    ("07/28", "07/27"),
    ("CPA 00.41.10", ""),
)


@pytest.mark.parametrize(("old", "new"), IN_ANY_LANGUAGE)
@BOTH
def test_row_in_another_form(bill: MadeBill, old: str, new: str) -> None:
    """Without one of its texts, nobody knows what the rest of a row means."""
    assert read_incomplete(edit(bill, old, new)).failure


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("00-000-0731 mobile number fees", "00-000-0732 mobile number fees"),
        ("Mobile number 00-000-0731", "Mobile number 00-000-0732"),
        ("Mobile number 00-000-0732", "Mobile number 00-000-0731"),
        ("There are no fees to invoice.", ""),
        ("There are no fees to invoice.", "Fees come later."),
        ("Telecom services", "Handling fee"),
    ],
)
def test_line_that_says_something_else(old: str, new: str) -> None:
    assert read_incomplete(edit(PLAIN, old, new)).failure


def test_number_of_another_phone_with_unknown_labels() -> None:
    """The rows belong to the number above them."""
    leftovers = list_leftovers(edit(FOREIGN, "00-000-0731 card costs", "00-000-0732 card costs"))

    assert "00-000-0732 card costs" in " ".join(leftovers)


@pytest.mark.parametrize("text", ["Closing balance", "Every year", "7,00"])
def test_stray_row(text: str) -> None:
    """A line between two rows is no row."""
    stray = Stray(2, 39.6, 326, text)

    assert text in list_leftovers(with_stray(PLAIN, stray))


def test_no_fees_without_the_name_of_a_group() -> None:
    """The sentence is not the rest of the name of the item above it."""
    leftovers = list_leftovers(edit(PLAIN, "Per call", "", 1))

    assert "There are no fees to invoice." in " ".join(leftovers)


def test_two_rows_with_one_number() -> None:
    assert read_incomplete(vary(PLAIN, phones=(FIRST, FIRST))).failure


def test_state_in_the_name_of_an_item() -> None:
    """An item can be a refund, but no item is called cancelled."""
    assert list_warnings(with_one_item(PLAIN, name="Fog horn cancelled")) == ["unknown_message"]
    assert not list_warnings(with_one_item(PLAIN, name="REFUND"))


def test_words_and_a_colon_in_the_name_of_an_item() -> None:
    """The names of real items have them, so they cause no warning."""
    bill = with_one_item(PLAIN, name="Tide chart: March")

    assert list_items(bill)[0]["name"] == "Tide chart: March"
    assert not list_warnings(bill)


@pytest.mark.parametrize("price", ["0,95", "95,85", "4895,85", "94895,85", "694895,85"])
@BOTH
def test_growing_amounts(bill: MadeBill, price: str) -> None:
    item = list_items(with_one_item(bill, price=price, quantity="1"))[0]

    assert item["unit_price"] == price.replace(",", ".")


@BOTH
def test_unit_of_two_words(bill: MadeBill) -> None:
    item = FOG_HORN._replace(unit="data unit")
    printed = with_items(bill, item)

    assert list_items(printed)[0]["unit"] == "data unit"
    assert not list_warnings(printed)


def test_state_in_a_unit() -> None:
    item = FOG_HORN._replace(unit="not paid")

    assert list_warnings(with_items(PLAIN, item)) == ["unknown_message"]


@pytest.mark.parametrize("quantity", ["1000,00", "731,73", "98765,43"])
def test_large_quantity(quantity: str) -> None:
    item = list_items(with_one_item(PLAIN, quantity=quantity))[0]

    assert item["quantity"] == quantity.replace(",", ".")


def test_quantity_without_a_price() -> None:
    """A price of zero proves no quantity, and a comma before three digits can stand for a thousand."""
    assert list_warnings(with_one_item(PLAIN, quantity="1,000", price="0,00")) == ["ambiguous_number"]
    assert not list_warnings(with_one_item(PLAIN, quantity="731,73", price="0,00"))
