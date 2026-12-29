"""Tests of the seller, the buyer and the details in the blue design of billingo."""

import pytest
from billingo_blue import PLAIN, list_leftovers, read_fields, vary

TAX_NUMBER = "20000025-2-25"
ADDRESS = PLAIN.buyer_address[:-1]
ISSUE, SUPPLY, DUE, _ = PLAIN.details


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
