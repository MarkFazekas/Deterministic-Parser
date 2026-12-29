"""Checks the names and addresses of Invoice / Rounded Table, which are free text."""

import pytest
from rounded_table import PLAIN, is_left, list_warnings, read_fields, vary

LABELS = ("Order number: 5", "Total: 17", "Ship to", "Tax ID: 31 Paid", "Tax ID: 3.4.2031")


@pytest.mark.parametrize("line", ["Tax ID: EX31", "VAT Number: EX31"])
def test_a_tax_number_has_its_own_field(line: str) -> None:
    invoice = vary(buyer=("Sam", line), ship_to=("Kim", line))
    fields = read_fields(invoice)

    assert fields["buyer_tax_number"] == "EX31"
    assert fields["ship_to_tax_number"] == "EX31"
    assert fields["buyer"] == "Sam"


def test_a_tax_number_can_stand_behind_the_name() -> None:
    fields = read_fields(vary(buyer=("Oak Ltd. (Tax ID EX31)", *PLAIN.buyer)))

    assert fields["buyer_tax_number"] == "EX31"
    assert fields["buyer"].startswith("Oak Ltd.\nSam")


@pytest.mark.parametrize("line", LABELS)
def test_a_known_label_in_an_address_is_left(line: str) -> None:
    assert is_left(line, vary(buyer=(*PLAIN.buyer, line)))


def test_two_tax_numbers_are_left() -> None:
    invoice = vary(buyer=("Sam", "Tax ID: EX31", "Tax ID: EX32"))

    assert is_left("Tax ID: EX32", invoice)


def test_an_unknown_label_in_an_address_is_reported() -> None:
    invoice = vary(buyer=(*PLAIN.buyer, "Fax: 23"))

    assert list_warnings(invoice) == ["labelled_line_in_text"]


@pytest.mark.parametrize("heading", ["Bill to", "Ship from"])
def test_another_heading_is_left(heading: str) -> None:
    assert is_left(heading, vary(heading=heading))


def test_a_known_label_in_the_footer_is_left() -> None:
    assert is_left("Invoice number: 8", vary(numbers=("Invoice number: 8",)))
    assert is_left("Paid", vary(contact=("www.maple.example", "Paid")))


@pytest.mark.parametrize(
    "line", ["Total €5.00", "Total: 5", "VAT 20% €242.00", "VAT EUR 242.00", "Credit invoice", "Invoice"]
)
def test_an_amount_or_a_title_in_the_footer_is_left(line: str) -> None:
    assert is_left(line, vary(numbers=("Company no. 00000031", line)))


@pytest.mark.parametrize("line", ["Tax ID: EX31", "VAT: EX31", "VAT Number: EX31", "Total Bank: 31"])
def test_the_seller_has_numbers_of_its_own(line: str) -> None:
    assert read_fields(vary(numbers=(line,)))["seller_details"] == line
