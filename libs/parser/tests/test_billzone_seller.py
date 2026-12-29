"""Tests of the seller of billzone, of its bank and of the footer, which repeats both."""

import pytest
from billzone import PLAIN, has_leftover, list_leftovers, read_complete, read_fields, vary

WEBSITE, SELLER_NUMBER, SELLER_VAT_ID = PLAIN.codes
METHOD, BANK_NUMBER, LONG_NUMBER, SWIFT = PLAIN.bank


def test_footer_number_is_returned_as_variable_text() -> None:
    texts = {text.name: text.text for text in read_complete(PLAIN).variable_texts}

    assert texts == {"footer_number": "7.1.4"}


@pytest.mark.parametrize("number", ["7", "Paid", "7.1.4 7", "2031-02-04"])
def test_other_text_at_the_footer_number_is_a_leftover(number: str) -> None:
    assert list_leftovers(vary(footer_number=number)) == [number]


@pytest.mark.parametrize("provider", ["Paid", "gnome-billing.example.com Paid", "gnome-billing.example.com 7"])
def test_other_service_provider_is_a_leftover(provider: str) -> None:
    assert list_leftovers(vary(provider=provider))


@pytest.mark.parametrize(
    "codes",
    [
        (WEBSITE, "Paid"),
        (WEBSITE, "7"),
        (WEBSITE, "2031-02-04"),
        (WEBSITE, "Tax number 70000007"),
        (WEBSITE, f"{SELLER_NUMBER} 7"),
        (WEBSITE, f"{SELLER_NUMBER} Paid"),
        (SELLER_NUMBER, WEBSITE),
        (WEBSITE, SELLER_NUMBER, SELLER_VAT_ID, "70000000"),
    ],
)
def test_other_text_at_the_seller_is_a_leftover(codes: tuple[str, ...]) -> None:
    assert codes[-1] in list_leftovers(vary(codes=codes))


@pytest.mark.parametrize(
    "bank",
    [
        (METHOD, LONG_NUMBER, BANK_NUMBER, SWIFT),
        (METHOD, "70000007-70000071", LONG_NUMBER, SWIFT),
        (METHOD, BANK_NUMBER, LONG_NUMBER, "Paid"),
        (METHOD, BANK_NUMBER, f"{LONG_NUMBER} 7", SWIFT),
        ("CARD - Other Bank", BANK_NUMBER, LONG_NUMBER, SWIFT),
        ("Made-up Bank", BANK_NUMBER, LONG_NUMBER, SWIFT),
        (METHOD, BANK_NUMBER, LONG_NUMBER),
        (METHOD, BANK_NUMBER, "Paid", LONG_NUMBER),
        (METHOD, BANK_NUMBER, LONG_NUMBER, LONG_NUMBER),
    ],
)
def test_bank_that_is_not_in_the_footer_is_a_leftover(bank: tuple[str, ...]) -> None:
    footer = (
        "Gnomes Test Ltd",
        "70007 Invented Town, 7 Made-up Way",
        "gnomes.example.com;",
        f"Made-up Bank; {BANK_NUMBER}; IBAN: {LONG_NUMBER}; SWIFT: {SWIFT};",
    )

    assert has_leftover(vary(bank=bank, footer=footer), bank[-1])


@pytest.mark.parametrize(
    "footer",
    [
        (),
        ("Gnomes Test Ltd",),
        ("Gnomes Test Ltd", "70007 Invented Town, 7 Made-up Way", "other.example.com;"),
        ("Other Test Ltd", "70007 Invented Town, 7 Made-up Way", "gnomes.example.com;"),
        ("Gnomes Test Ltd", "70007 Invented Town, 7 Made-up Way", "gnomes.example.com;", "Paid"),
        ("Gnomes Test Ltd", "70007 Invented Town, 7 Made-up Way", "gnomes.example.com;", "Paid;"),
    ],
)
def test_footer_with_other_texts_is_a_leftover(footer: tuple[str, ...]) -> None:
    assert list_leftovers(vary(bank=("CASH",), footer=footer))


def test_way_of_payment_can_have_a_dash() -> None:
    footer = ("Gnomes Test Ltd", "70007 Invented Town, 7 Made-up Way", "gnomes.example.com;")
    fields = read_fields(vary(bank=("CARD - Made-up Bank",), footer=footer))

    assert fields["payment_method"] == "CARD - Made-up Bank"
    assert "bank_name" not in fields


def test_footer_can_break_the_address() -> None:
    footer = ("Gnomes Test Ltd", "70007 Invented Town, 7 Made-", "up Way", "gnomes.example.com;")

    fields = read_fields(vary(bank=("CASH",), footer=footer))

    assert fields["seller_name"] == "Gnomes Test Ltd"


def test_long_name_of_the_seller_has_two_lines() -> None:
    name = ("Gnomes and Other Garden Figures", "Test Ltd")

    fields = read_fields(vary(seller=name, bank=("CASH",)))

    assert fields["seller_name"] == "\n".join(name)


@pytest.mark.parametrize("method", ["2031-02-04", "17.50 EUR", "Payment due", "Paid", "Refunded", "CARD: 7"])
def test_other_text_as_a_way_of_payment_is_a_leftover(method: str) -> None:
    with_bank = (f"{method} - Made-up Bank", BANK_NUMBER, LONG_NUMBER, SWIFT)

    assert has_leftover(vary(bank=(method,)), method)
    assert has_leftover(vary(bank=with_bank), method)


def test_credit_card_is_a_way_of_payment() -> None:
    assert read_fields(vary(bank=("Credit card",)))["payment_method"] == "Credit card"
