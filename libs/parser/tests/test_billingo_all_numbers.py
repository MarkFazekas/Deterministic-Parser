"""Tests of the numbers without a label in all designs of billingo: those in names and addresses, and that of the document."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from billingo_all import EACH_DESIGN

if TYPE_CHECKING:
    from billingo_all import Design

pytestmark = EACH_DESIGN
TAX_NUMBER = "90000039-3-39"
EU_TAX_NUMBERS = (
    "EX90000039",
    "ATU90000039",
    "ES90000039X",
    "ESX9000003X",
    "FRX9900000039",
    "IE9000039X",
    "IE9000039EX",
    "NL900000039B39",
    "RO39",
    "RO390039",
    "RO9000003939",
    "CY90000039X",
)
# Forms that nobody knows, or a word beside the number.
OTHER_NUMBERS = (
    "DE 900000039",
    "EX 9000 0039",
    "GB 900 0000 39",
    "EXX-900.000.039 EX",
    "931 731 939",
    "90.000.039/3939-39",
    "39-9000003",
    "9000003",
    "EX9000003",
    "90000039-3-39 X",
    "90000039-3-39 HU",
    "90000039-3-39VOID",
    "90000039-3-397",
    "90000039 -3-39",
    "90000039 3 39",
    "Tax 90000039-3-39",
    "31 Invented Way 9000039",
    "CH123456",
    "EX39003",
    "RO 390039",
    # In groups, beside words that could be those of an address.
    "Tax number EX 931 731 939",
    "Tax number 90 000 00039",
    "EX 931 731 939 Springs",
    "Springs EX 931 731 939",
    "931 731 939 Springs",
    "Phone 90 000 0039",
    "Springs 900.000.039 door",
    "Springs 90/000/0039",
)
PLACES = range(4)


def add_line(design: Design, place: int, line: str) -> Any:  # noqa: ANN401 -- each design has documents of its own
    """Adds a line to the address of the buyer."""
    address = list(design.plain.buyer_address)
    address.insert(place, line)
    return design.vary(buyer_address=tuple(address))


@pytest.mark.parametrize("number", [TAX_NUMBER, *EU_TAX_NUMBERS])
def test_tax_number_is_known_by_its_form(design: Design, number: str) -> None:
    changed = design.vary(buyer_address=(*design.plain.buyer_address, number))
    plain = design.read_fields(design.plain)

    assert "buyer_tax_number" not in plain
    assert design.read_fields(changed) == {**plain, "buyer_tax_number": number}
    assert not design.list_warnings(changed)


@pytest.mark.parametrize("number", OTHER_NUMBERS)
@pytest.mark.parametrize("place", PLACES)
def test_other_number_in_an_address_is_a_warning(design: Design, place: int, number: str) -> None:
    changed = add_line(design, place, number)

    assert design.list_warnings(changed) == ["unusual_number"]
    assert f'"{number}"' in design.read_complete(changed).warnings[0].message
    assert number in design.read_fields(changed)["buyer_address"]


@pytest.mark.parametrize("number", OTHER_NUMBERS)
def test_other_number_in_a_name_is_a_warning(design: Design, number: str) -> None:
    changed = design.vary(buyer_name=("Kim Placeholder", number))

    assert design.list_warnings(changed) == ["unusual_number"]
    assert f'"{number}"' in design.read_complete(changed).warnings[0].message


@pytest.mark.parametrize("number", [TAX_NUMBER, "EX90000039", "RO390039"])
@pytest.mark.parametrize("place", PLACES[:-1])
def test_tax_number_inside_an_address_is_a_leftover(design: Design, place: int, number: str) -> None:
    """It may be that of somebody else."""
    named = design.vary(buyer_name=("Kim Placeholder", number))
    for changed in (add_line(design, place, number), named):
        assert number in design.list_leftovers(changed)
        last = replace(changed, buyer_address=(*changed.buyer_address, TAX_NUMBER))
        assert number in design.list_leftovers(last)


def test_tax_number_far_below_an_address_is_a_leftover(design: Design) -> None:
    address = (*design.plain.buyer_address, "", TAX_NUMBER)

    assert TAX_NUMBER in design.list_leftovers(design.vary(buyer_address=address))


@pytest.mark.parametrize(
    "last",
    [
        "900039",
        "31 Invented Way 900039",
        "9 Made-up Road 31, 3rd floor, door 39",
        "17 Invented Quay 25/2",
        "Sampleland",
        "EX 390 00 Springs 1",
        "EX-390 00 Springs",
        "9 Made-up Road 31-33, door 3",
        "Post box 3939, 00039 Springs",
        "EX3900",
    ],
)
def test_usual_line_of_an_address_is_no_warning(design: Design, last: str) -> None:
    for address in (("Test Springs", last), (last, "Test Springs")):
        assert not design.list_warnings(design.vary(buyer_address=address))


def test_tax_number_of_the_seller_needs_its_label(design: Design) -> None:
    address = (*design.plain.seller_address, "30000099-3-31")

    assert "30000099-3-31" in design.list_leftovers(design.vary(seller_address=address))
    usual = design.vary(seller_address=(*design.plain.seller_address, "CH123456"))
    assert design.list_warnings(usual) == ["unusual_number"]


@pytest.mark.parametrize("number", ["KIT-2031-31A", "KIT-2031-31PAID", "2031-31X", "KIT-2031PAID-31", "5KIT-2031-31"])
def test_text_that_touches_the_number_of_the_document(design: Design, number: str) -> None:
    changed = design.vary(number=(number,))

    assert design.read_fields(changed)["invoice_number"] == number
    assert design.list_warnings(changed) == ["unusual_number"]


@pytest.mark.parametrize("number", ["KIT-2031-31", "KIT/31", "K31", "31", "A-KIT-2031-31"])
def test_usual_number_of_a_document(design: Design, number: str) -> None:
    assert not design.list_warnings(design.vary(number=(number,)))
