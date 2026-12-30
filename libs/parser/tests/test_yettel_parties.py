"""Tests of Invoice / Yettel: the seller, the payer and the customer."""

from typing import TYPE_CHECKING

import pytest
from yettel import BOTH, PLAIN, edit, find_messages, list_leftovers, list_warnings, read_complete, read_fields, vary

if TYPE_CHECKING:
    from made_yettel_pages import MadeBill

LONG = ("Society of Friends of the Old Lantern", "and Fog Horn of Pretend Springs")
ADDRESS = "Pretend Springs\n19 Invented Road\n00619"


def test_parties() -> None:
    fields = read_fields(PLAIN)

    assert fields["seller_name"] == "Lantern Signals Test Ltd."
    assert fields["seller_bank_account"] == "00000000-00000073-00000000"
    assert (fields["seller_website"], fields["seller_phone"]) == ("www.lantern.example", "0073")
    assert fields["buyer_address"] == "00619 Pretend Springs\n19 Invented Road"
    assert (fields["payer_name"], fields["payer_address"]) == ("Sample Placeholder", ADDRESS)


@BOTH
def test_name_on_two_lines(bill: MadeBill) -> None:
    """The address of the customer shows where the name ends, and so does that name for the payer."""
    buyer = (*LONG, *bill.buyer[1:])
    payer = (*LONG, *bill.payer[1:])
    fields = read_fields(vary(bill, buyer=buyer, payer=payer))

    assert fields["buyer_name"] == fields["payer_name"] == "\n".join(LONG)
    assert fields["payer_address"] == ADDRESS


def test_another_payer_with_a_name_on_two_lines() -> None:
    """Nothing tells where the name ends, so the lines are left over."""
    payer = (*LONG, *PLAIN.payer[1:])
    leftovers = list_leftovers(vary(PLAIN, payer=payer))

    assert set(LONG) <= set(leftovers)


@pytest.mark.parametrize(
    "lines",
    [
        ("Sample Placeholder", "Pretend Springs", "19 Invented Road"),
        ("Sample Placeholder", "00619 Pretend Springs"),
        ("Sample Placeholder", "00619 Pretend Springs", "00619 Pretend Springs"),
        ("00619 Pretend Springs", "19 Invented Road"),
        ("Sample Placeholder", "00619 Pretend Springs", "19 Invented Road", "Back door", "Upper floor"),
        ("Sample Placeholder", "00619 Pretend Springs", "", "19 Invented Road"),
        ("Total: 7", "00619 Pretend Springs", "19 Invented Road"),
    ],
)
def test_unclear_customer(lines: tuple[str, ...]) -> None:
    assert lines[0] in list_leftovers(vary(PLAIN, buyer=lines))


def test_label_in_the_address() -> None:
    """A known label shows that the line is another part of the document."""
    leftovers = list_leftovers(edit(PLAIN, "19 Invented Road", "Closing balance 7"))

    assert "Closing balance 7" in " ".join(leftovers)


@pytest.mark.parametrize(
    ("line", "code"),
    [
        ("Fax: 23", "labelled_line_in_text"),
        ("Cancelled", "unknown_message"),
        ("This invoice is void", "unknown_message"),
        ("19 Invented Road 7317 3173", "unusual_number"),
    ],
)
def test_doubtful_line_of_customer(line: str, code: str) -> None:
    buyer = (*PLAIN.buyer[:2], line)

    assert list_warnings(vary(PLAIN, buyer=buyer)) == [code]


@pytest.mark.parametrize(
    ("place", "line"),
    [
        (2, "Tax administration number: 00000073-0-00 7"),
        (2, "Bank account: 00000073-0-00"),
        (3, "Bank account: 00000073-0-00"),
        (3, "Bank account: 00000000-00000073 Paid"),
        (4, "www.lantern.example - Fax: 0073"),
        (4, "www.lantern.example - Customer service: Paid"),
    ],
)
def test_unclear_line_of_seller(place: int, line: str) -> None:
    seller = list(PLAIN.seller)
    seller[place] = line

    leftovers = list_leftovers(vary(PLAIN, seller=tuple(seller)))
    assert line.rpartition(": ")[2] in " ".join(leftovers)


@pytest.mark.parametrize("count", [1, 4, 6])
def test_seller_with_other_lines(count: int) -> None:
    lines = (*PLAIN.seller, "One more line")[:count]

    leftovers = list_leftovers(vary(PLAIN, seller=lines))

    assert set(lines) <= set(leftovers)


def test_unusual_tax_number() -> None:
    bill = edit(PLAIN, PLAIN.seller[2], "Tax administration number: 0000073")

    assert list_warnings(bill) == ["unusual_number"]


@BOTH
def test_missing_parties(bill: MadeBill) -> None:
    empty = vary(bill, seller=(), brand="Customer", payer=(), buyer=())

    assert find_messages(read_complete(empty), "part_missing").endswith("for: seller, payer, buyer.")
