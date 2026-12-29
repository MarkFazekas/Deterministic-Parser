"""Tests of the seller, the buyer and the details of billingo."""

import pytest
from billingo import PLAIN, list_leftovers, list_warnings, read_fields, vary

TAX_NUMBER = "90000039-3-39"
DUE, _ = PLAIN.right


def test_tax_number_of_the_old_design_has_no_label() -> None:
    old = vary(buyer_address=(*PLAIN.buyer_address, TAX_NUMBER), buyer=())

    assert read_fields(old) == read_fields(PLAIN)
    assert not list_warnings(old)


@pytest.mark.parametrize("address", [(TAX_NUMBER, "00039"), ("30000099-3-39", TAX_NUMBER)])
def test_tax_number_in_an_address_is_a_leftover(address: tuple[str, ...]) -> None:
    assert list_leftovers(vary(buyer_address=address))
    assert list_leftovers(vary(buyer_address=address, buyer=()))


@pytest.mark.parametrize("name", ["seller_address", "buyer_address"])
def test_label_in_an_address_is_a_leftover(name: str) -> None:
    known, unknown = ("Sample City", "DUE DATE: 7"), ("Sample City", "Late fee: 7")

    assert list_leftovers(vary(**{name: known}))
    assert list_warnings(vary(**{name: unknown})) == ["labelled_line_in_text"]


@pytest.mark.parametrize("name", [("Kites", "Test Ltd"), ("Kites", "Test", "Ltd")])
def test_long_name_keeps_its_lines(name: tuple[str, ...]) -> None:
    fields = read_fields(vary(seller_name=name))

    assert fields["seller_name"] == "\n".join(name)


@pytest.mark.parametrize("name", [(), ("Kites", "", "Ltd")])
def test_name_out_of_its_place_is_a_leftover(name: tuple[str, ...]) -> None:
    assert list_leftovers(vary(seller_name=name))


@pytest.mark.parametrize("place", range(len(PLAIN.seller)))
@pytest.mark.parametrize("added", [" DUE DATE: 7", " BUYER", " 7", " 2031. 02. 03."])
def test_text_behind_a_number_is_a_leftover(place: int, added: str) -> None:
    rows = list(PLAIN.seller)
    label, printed = rows[place]
    rows[place] = (label, printed + added)

    assert list_leftovers(vary(seller=tuple(rows)))


def test_word_that_touches_a_number_is_no_part_of_it() -> None:
    assert list_leftovers(vary(buyer=(("{tax_number}", f"{TAX_NUMBER}Paid"),)))
    assert list_leftovers(vary(number=("KIT-2031-31Paid",)))


@pytest.mark.parametrize("printed", ["Paid", "2031. 02. 30.", "2031.02.03.", "03. 02. 2031.", "2031. 02. 03. 7"])
def test_other_date_is_a_leftover(printed: str) -> None:
    for name in ("left", "right"):
        (label, _), second = getattr(PLAIN, name)
        rows = ((label, printed), second)
        assert list_leftovers(vary(**{name: rows}))


@pytest.mark.parametrize("printed", ["2031. 02. 03.", "7", "613 Ft", "Card TOTAL DUE", "Card\nPaid"])
def test_other_payment_method_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(right=(DUE, ("{method}", printed))))


def test_long_code_goes_on_on_the_next_line() -> None:
    # The label stands alone, because a code without spaces does not fit beside it.
    first, second = "EX" + "31" * 21, "3131"
    row = ("{iban}", f"\n{first}\n{second}")
    fields = read_fields(vary(seller=(row,)))

    assert fields["iban"] == first + second
