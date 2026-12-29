"""Tests of what the pages of Invoice / Transaction Details tell about the seller: its name and its contacts."""

import pytest
from transaction_details import is_left, read_fields, vary, without


def test_seller_whose_name_has_a_word_of_a_return() -> None:
    name = "No Return Paid Goods"
    fields = read_fields(vary(title=f"Payment sent to {name}", receiver=(name,)))

    assert fields["title"] == "Payment sent to No Return Paid Goods"
    assert fields["receiver"] == name


@pytest.mark.parametrize("number", ["+1 555 0100", "555-010-0200", "(555) 010 0200", "01.23.45.67.89", "555.010.0200"])
def test_number_of_the_seller(number: str) -> None:
    fields = read_fields(vary(receiver=("Maple Test Goods", number)))

    assert fields["receiver_contact"] == number


# The box stands a little nearer if the line about the receiver is missing.
@pytest.mark.parametrize("distance", [18.5, 19.26, 21])
def test_help_without_the_status_of_the_receiver(distance: float) -> None:
    fields = read_fields(vary(receiver_status="", to_help=distance))

    assert fields == without("receiver_status")


@pytest.mark.parametrize("title", ["Payment sent to", "Invoice from"])
@pytest.mark.parametrize("end", ["Refunded", "was refunded", "Canceled", "Pending", "- Paid", "Voided", "On hold"])
def test_title_that_tells_of_a_return_behind_the_name(title: str, end: str) -> None:
    text = f"{title} Maple Test Goods {end}"

    assert is_left(text, vary(title=text))


@pytest.mark.parametrize("receiver", [(), ("Cedar Test Goods",)])
def test_title_of_a_return_with_no_such_receiver(receiver: tuple[str, ...]) -> None:
    title = "Payment sent to Maple Test Goods Refunded"

    assert is_left(title, vary(title=title, receiver=receiver, receiver_status=""))


@pytest.mark.parametrize("line", ["Paid", "7", "12.50", "VAT ID: 17", "hello@maple.example Paid", "Phone 23"])
def test_unknown_contact(line: str) -> None:
    assert is_left(line, vary(receiver=("Maple Test Goods", line)))


@pytest.mark.parametrize(
    "line",
    [
        "2031-10-04",
        "04.10.2031",
        "10/04/2031",
        "04 / 10 / 2031",
        "04.Oct.2031",
        "04.10.31 - 05.10.31",
        "2031-10-04 15:07",
        "55.10 - 49.05",
        "55.10-49.05",
        "1234567.10",
        "55.10USD",
        "USD55.10",
    ],
)
def test_date_or_amount_is_no_contact(line: str) -> None:
    assert is_left(line, vary(receiver=("Maple Test Goods", line)))


def test_name_that_wraps_is_no_contact() -> None:
    name = ("MapleTestGoods" * 9, "MapleTestGoods")
    fields = read_fields(vary(title="", receiver=(*name, "hello@maple.example")))

    assert fields["receiver"] == "\n".join(name)
    assert fields["receiver_contact"] == "hello@maple.example"
