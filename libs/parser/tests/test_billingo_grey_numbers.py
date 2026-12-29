"""Tests of a tax number without a label in the older design of billingo, in forms that are known and others."""

import pytest
from billingo_grey import PLAIN, list_warnings, read_complete, read_fields, vary

ADDRESS = PLAIN.buyer_address
# Forms that nobody knows, or a word beside the number.
OTHER_NUMBERS = (
    "DE 900000039",
    "GB 900 0000 39",
    "931 731 939",
    "90000039-3-39 X",
    "90000039 -3-39",
    "Tax 90000039-3-39",
)


@pytest.mark.parametrize("number", OTHER_NUMBERS)
@pytest.mark.parametrize("place", range(len(ADDRESS) + 1))
def test_other_number_in_an_address_is_a_warning(number: str, place: int) -> None:
    address = list(ADDRESS)
    address.insert(place, number)

    changed = vary(buyer_address=tuple(address), buyer=())
    assert list_warnings(changed) == ["unusual_number"]


@pytest.mark.parametrize("number", OTHER_NUMBERS)
def test_other_number_in_a_name_is_a_warning(number: str) -> None:
    changed = vary(buyer_name=(*PLAIN.buyer_name, number), buyer=())

    assert list_warnings(changed) == ["unusual_number"]
    assert number in read_complete(changed).warnings[0].message


def test_short_number_at_the_end_is_a_warning() -> None:
    """Two letters with five digits can be a postal code on another line."""
    at_the_end = vary(buyer_address=(*ADDRESS, "CH123456"), buyer=())
    above = vary(buyer_address=("CH123456", *ADDRESS), buyer=())

    assert list_warnings(at_the_end) == ["unusual_number"]
    assert not list_warnings(above)


@pytest.mark.parametrize("last", ["900039", "31 Invented Way 900039", "9 Made-up Road 31, 3rd floor, door 39"])
def test_usual_end_of_an_address_is_no_warning(last: str) -> None:
    assert not list_warnings(vary(buyer_address=("Test Springs", last)))


@pytest.mark.parametrize(
    "number",
    [
        "ATU90000039",
        "ES90000039X",
        "FRX9900000039",
        "IE9000039X",
        "NL900000039B39",
        "RO39",
        "RO9000003939",
        "CY90000039X",
    ],
)
def test_numbers_of_other_countries_are_usual(number: str) -> None:
    changed = vary(buyer_address=(*ADDRESS, number), buyer=())

    assert read_fields(changed)["buyer_tax_number"] == number
    assert not list_warnings(changed)
