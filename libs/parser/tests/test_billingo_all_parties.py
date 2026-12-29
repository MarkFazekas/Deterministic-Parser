"""Tests of the names, the addresses and the labelled numbers in all designs of billingo."""

from typing import TYPE_CHECKING

import pytest
from billingo_all import EACH_DESIGN

if TYPE_CHECKING:
    from billingo_all import Design

pytestmark = EACH_DESIGN


@pytest.mark.parametrize("name", ["seller_address", "buyer_address"])
def test_label_in_an_address_is_a_leftover(design: Design, name: str) -> None:
    known = design.vary(**{name: ("Sample City", "DUE DATE: 7")})
    unknown = design.vary(**{name: ("Sample City", "Late fee: 7")})

    assert design.list_leftovers(known)
    assert design.list_warnings(unknown) == ["labelled_line_in_text"]


@pytest.mark.parametrize("lines", range(1, 6))
def test_long_name_keeps_its_lines(design: Design, lines: int) -> None:
    name = ("Kites",) * lines
    fields = design.read_fields(design.vary(seller_name=name, buyer_name=name))

    assert fields["seller_name"] == fields["buyer_name"] == "\n".join(name)


@pytest.mark.parametrize("name", [(), ("Kites", "", "Ltd")])
def test_name_out_of_its_place_is_a_leftover(design: Design, name: tuple[str, ...]) -> None:
    assert design.list_leftovers(design.vary(seller_name=name))


@pytest.mark.parametrize("place", range(7))
@pytest.mark.parametrize("added", [" DUE DATE: 7", " BUYER", " 7", " 2031. 02. 03."])
def test_text_behind_a_number_is_a_leftover(design: Design, place: int, added: str) -> None:
    rows = list(design.plain.seller)
    label, printed = rows[place]
    rows[place] = (label, printed + added)

    assert design.list_leftovers(design.vary(seller=tuple(rows)))


@pytest.mark.parametrize("place", range(3))
@pytest.mark.parametrize("touching", ["VOID", "-7"])
def test_text_that_touches_a_number_is_a_warning(design: Design, place: int, touching: str) -> None:
    rows = list(design.plain.seller)
    label, printed = rows[place]
    rows[place] = (label, printed + touching)
    changed = design.vary(seller=tuple(rows))

    assert design.list_warnings(changed) == ["unusual_number"]


@pytest.mark.parametrize(
    ("label", "printed", "codes"),
    [
        ("{registration}", "31-30-000031", []),
        ("{registration}", "3130000031", []),
        ("{registration}", "30000031", []),
        ("{registration}", "313000003", ["unusual_number"]),
        ("{swift}", "SAMPLE31", []),
        ("{swift}", "SAMPLE31XXX", []),
        ("{swift}", "SAMPLE3100", ["unusual_number"]),
        # The name of a bank can have a digit.
        ("{bank}", "Kite31", []),
    ],
)
def test_form_of_a_number_of_the_seller(design: Design, label: str, printed: str, codes: list[str]) -> None:
    changed = design.vary(seller=((label, printed),))

    assert printed in design.read_fields(changed).values()
    assert design.list_warnings(changed) == codes


@pytest.mark.parametrize(
    ("printed", "codes"),
    [
        ("EX33300000313100000300000031", []),
        ("EX33-30000031-31000003-00000031", []),
        ("EX34300000313100000300000031", ["invalid_iban"]),
        ("EX33-30000031-31000003-000000311", ["invalid_iban"]),
        ("EX333000003131", ["invalid_iban"]),
    ],
)
def test_check_digits_of_an_iban(design: Design, printed: str, codes: list[str]) -> None:
    changed = design.vary(seller=(("{iban}", printed),))

    assert design.read_fields(changed)["iban"] == printed
    assert design.list_warnings(changed) == codes
