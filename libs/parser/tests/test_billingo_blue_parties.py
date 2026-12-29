"""Tests of the seller, the buyer and the details in the blue design of billingo."""

import pytest
from billingo_blue import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary

TAX_NUMBER = "20000025-2-25"
ADDRESS = PLAIN.buyer_address[:-1]
ISSUE, SUPPLY, DUE, _ = PLAIN.details


@pytest.mark.parametrize(
    "number",
    [
        TAX_NUMBER,
        "EX20000025",
        "ATU20000025",
        "ESX2000002X",
        "FRX1200000255",
        "IE2000002EX",
        "NL200000255B25",
        "RO20",
        "RO200025",
        "RO2000002525",
        "CY20000025X",
    ],
)
def test_tax_number_of_the_buyer_is_known_by_its_form(number: str) -> None:
    """It has no label and stands directly below the address."""
    changed = vary(buyer_address=(*ADDRESS, number))
    fields = read_fields(changed)

    assert fields["buyer_tax_number"] == number
    assert fields["buyer_address"] == "\n".join(ADDRESS)
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "number",
    [
        "20000025-2-25VOID",
        "20000025-2-257",
        "2000002",
        "EX2000002",
        "EX 2000 0025",
        "20-2000002",
        "20.000.025/2025-25",
        "20000025-2-25 VOID",
        "EXX-200.000.025 EX",
        "20000025 2 25",
        "EX200025",
        "EX20002",
    ],
)
def test_other_number_below_an_address_is_a_warning(number: str) -> None:
    changed = vary(buyer_address=(*ADDRESS, number))

    assert list_warnings(changed) == ["unusual_number"]
    assert number in read_complete(changed).warnings[0].message
    assert "buyer_tax_number" not in read_fields(changed)


@pytest.mark.parametrize("last", ["200025", "17 Invented Quay 25/2", "Sampleland", "EX2000"])
def test_usual_end_of_an_address_is_no_warning(last: str) -> None:
    changed = vary(buyer_address=("Test Harbour", last))

    assert "buyer_tax_number" not in read_fields(changed)
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "address", [(TAX_NUMBER, "00025"), ("20000099-2-25", TAX_NUMBER), ("EX20000025", "Test Harbour")]
)
def test_tax_number_inside_an_address_is_a_leftover(address: tuple[str, ...]) -> None:
    assert list_leftovers(vary(buyer_address=address))


def test_short_code_inside_an_address_is_no_warning() -> None:
    """Only the last line can be the tax number, and a postal code can have letters too."""
    assert not list_warnings(vary(buyer_address=("EX20002", "Test Harbour")))
    assert not list_warnings(vary(buyer_address=("Test Harbour", "EX20002", TAX_NUMBER)))


def test_tax_number_of_the_seller_needs_its_label() -> None:
    address = (*PLAIN.seller_address, "70000099-7-17")

    assert list_leftovers(vary(seller_address=address))


@pytest.mark.parametrize("place", range(3))
@pytest.mark.parametrize("touching", ["VOID", "-7"])
def test_text_that_touches_a_number_is_a_warning(place: int, touching: str) -> None:
    rows = list(PLAIN.seller)
    label, printed = rows[place]
    rows[place] = (label, printed + touching)

    assert list_warnings(vary(seller=tuple(rows))) == ["unusual_number"]


@pytest.mark.parametrize(
    ("printed", "codes"),
    [
        ("EX82700000171700000700000017", []),
        ("EX82-70000017-17000007-00000018", ["invalid_iban"]),
        ("EX82-70000017-17000007-000000177", ["invalid_iban"]),
    ],
)
def test_check_digits_of_an_iban(printed: str, codes: list[str]) -> None:
    changed = vary(seller=(("{iban}", printed),))

    assert read_fields(changed)["iban"] == printed
    assert list_warnings(changed) == codes


def test_bank_with_a_digit_is_no_unusual_number() -> None:
    assert not list_warnings(vary(seller=(("{bank}", "Lamp17"),)))


@pytest.mark.parametrize("name", ["seller_address", "buyer_address"])
def test_label_in_an_address_is_a_leftover(name: str) -> None:
    known, unknown = ("Sample Harbour", "DUE DATE: 7"), ("Sample Harbour", "Lamp oil: 7")

    assert list_leftovers(vary(**{name: known}))
    assert list_warnings(vary(**{name: unknown})) == ["labelled_line_in_text"]


@pytest.mark.parametrize("lines", range(1, 6))
def test_long_name_keeps_its_lines(lines: int) -> None:
    name = ("Lanterns",) * lines
    fields = read_fields(vary(seller_name=name, buyer_name=name))

    assert fields["seller_name"] == fields["buyer_name"] == "\n".join(name)


@pytest.mark.parametrize("name", [(), ("Lanterns", "", "Ltd")])
def test_name_out_of_its_place_is_a_leftover(name: tuple[str, ...]) -> None:
    assert list_leftovers(vary(seller_name=name))


@pytest.mark.parametrize("place", range(len(PLAIN.seller)))
@pytest.mark.parametrize("added", [" DUE DATE: 7", " BUYER", " 7", " 2032. 01. 15."])
def test_text_behind_a_number_is_a_leftover(place: int, added: str) -> None:
    rows = list(PLAIN.seller)
    label, printed = rows[place]
    rows[place] = (label, printed + added)

    assert list_leftovers(vary(seller=tuple(rows)))


@pytest.mark.parametrize("printed", ["Paid", "2032. 01. 32.", "2032.01.15.", "15. 01. 2032.", "2032. 01. 15. 7"])
@pytest.mark.parametrize("place", range(3))
def test_other_date_is_a_leftover(place: int, printed: str) -> None:
    details = list(PLAIN.details)
    column = details[place]
    assert column
    details[place] = (column[0], printed)

    assert list_leftovers(vary(details=tuple(details)))


def test_label_in_another_column_is_a_leftover() -> None:
    assert list_leftovers(vary(details=(SUPPLY, ISSUE, DUE, None)))


@pytest.mark.parametrize("printed", ["2032. 01. 15.", "7", "417 Ft", "Card TOTAL DUE", "Card\nPaid"])
def test_other_payment_method_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(details=(ISSUE, SUPPLY, DUE, ("{method}", printed))))


def test_long_payment_method_goes_on() -> None:
    printed = "Bank transfer when the lighthouse is ready".replace("the ", "the\n")
    method = ("{method}", printed)
    fields = read_fields(vary(details=(ISSUE, SUPPLY, DUE, method)))

    assert fields["payment_method"] == printed


def test_long_code_goes_on_on_the_next_line() -> None:
    # The label stands alone, because a code without spaces does not fit beside it.
    first, second = "EX" + "17" * 25, "1717"
    row = ("{iban}", f"\n{first}\n{second}")
    fields = read_fields(vary(seller=(row,)))

    assert fields["iban"] == first + second
