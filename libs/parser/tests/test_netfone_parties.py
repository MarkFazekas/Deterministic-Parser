"""Checks the seller and the buyer of Invoice / Netfone, and words that anybody can have written into the document."""

from typing import TYPE_CHECKING

import pytest
from netfone import BOTH, PLAIN, list_leftovers, list_warnings, put, read_fields, read_messages, vary

if TYPE_CHECKING:
    from made_netfone import MadeBill

STATE = "unknown_message"
# The fields with free text, and the place of the line that is changed.
FREE_TEXTS = (
    ("seller", 0),
    ("seller", 1),
    ("buyer_lines", 0),
    ("buyer_lines", 1),
    ("mailing", 1),
    ("notice", 0),
    ("legal", 0),
    ("term_values", 4),
)


@BOTH
@pytest.mark.parametrize("text", ["Invoice cancelled", "This invoice is void"])
@pytest.mark.parametrize("place", FREE_TEXTS)
def test_words_about_the_state(bill: MadeBill, place: tuple[str, int], text: str) -> None:
    changed = put(bill, *place, text)

    assert list_warnings(changed) == [STATE]


@BOTH
def test_words_about_the_state_as_a_bank(bill: MadeBill) -> None:
    line = bill.seller[2].replace("Pretend Bank", "Invoice cancelled")

    assert list_warnings(put(bill, "seller", 2, line)) == [STATE]


@BOTH
@pytest.mark.parametrize("name", ["Pretend Bank7", "7Pretend Bank"])
def test_digit_touches_the_name_of_the_bank(bill: MadeBill, name: str) -> None:
    line = bill.seller[2].replace("Pretend Bank", name)
    left = " ".join(list_leftovers(put(bill, "seller", 2, line)))

    assert name in left


@BOTH
@pytest.mark.parametrize("method", ["Bank transfer7", "7Bank transfer"])
def test_digit_touches_the_payment_method(bill: MadeBill, method: str) -> None:
    assert method in list_leftovers(put(bill, "term_values", 4, method))


def test_unknown_footnote() -> None:
    assert list_warnings(vary(footnote="*This is no invoice")) == [STATE]


@BOTH
@pytest.mark.parametrize("line", ["Tax number DE 123 456 789", "900 000 39 Test Town", "DE123456789"])
@pytest.mark.parametrize("field", ["buyer_lines", "mailing"])
@pytest.mark.parametrize("place", [0, 1])
def test_number_in_a_name_or_address(bill: MadeBill, field: str, place: int, line: str) -> None:
    codes = list_warnings(put(bill, field, place, line))

    assert set(codes) == {"labelled_line_in_text"}


def test_name_that_may_go_on_is_left() -> None:
    names = ("Paper Lantern Test Company for Bills that Nobody Pays", "Ever Again Ltd.")
    address, *others = PLAIN.seller[1:]
    seller = (*names, address, *others)

    assert list_leftovers(vary(seller=seller)) == [*names, address]


@BOTH
def test_long_buyer_moves_the_mailing_address(bill: MadeBill) -> None:
    *names, tax_number = bill.buyer_lines
    lines = (*names, "Second yard", "Third floor", tax_number)

    fields = read_fields(vary(bill, buyer_lines=lines))

    assert fields["buyer_address"] == "00501 Test Town\n5 Invented Road\nSecond yard\nThird floor"
    assert fields["mailing_address"] == "Sam Placeholder\n5 Invented Road\nTest Town 00501"


def test_foreign_tax_number_is_read_with_a_warning() -> None:
    bill = put(PLAIN, "buyer_lines", 3, "Tax number: AB12345678")

    assert read_fields(bill)["buyer_tax_number"] == "AB12345678"
    assert list_warnings(bill) == ["unusual_number"]


@BOTH
@pytest.mark.parametrize("line", ["Tax 5", "Fax: 23"])
def test_other_line_of_the_contact_is_left(bill: MadeBill, line: str) -> None:
    contact = (*bill.contact, line)
    left = " ".join(list_leftovers(vary(bill, contact=contact)))

    assert line in left


def test_missing_parties_are_reported() -> None:
    bill = vary(seller=(), contact=(), buyer_lines=(), mailing=())

    assert "seller, buyer." in read_messages(bill, "part_missing")
