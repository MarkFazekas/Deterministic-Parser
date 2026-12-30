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


@BOTH
def test_payer_with_a_street_on_two_lines(bill: MadeBill) -> None:
    """The name of the customer shows where the address starts."""
    name, *address = bill.payer
    address.insert(-1, "behind the old harbour")
    payer = (name, *address)
    fields = read_fields(vary(bill, payer=payer))

    assert fields["payer_name"] == "Sample Placeholder"
    assert fields["payer_address"] == "\n".join(payer[1:])


@pytest.mark.parametrize("street", [("1205 Harbour Avenue",), ("1205 Harbour Avenue", "Back door")])
@BOTH
def test_street_that_starts_like_a_town(bill: MadeBill, street: tuple[str, ...]) -> None:
    buyer = (*bill.buyer[:2], *street)
    printed = vary(bill, buyer=buyer)
    fields = read_fields(printed)

    assert fields["buyer_name"] == "Sample Placeholder"
    assert fields["buyer_address"] == "\n".join(buyer[1:])


def test_two_towns_of_another_payer() -> None:
    """Nothing tells which of the two lines is the town."""
    buyer = (*PLAIN.buyer[:2], "1205 Harbour Avenue", "Back door")
    payer = ("Lamp Placeholder", "Pretend Hills", "7 Invented Road", "00731")

    leftovers = list_leftovers(vary(PLAIN, buyer=buyer, payer=payer))

    assert set(buyer) <= set(leftovers)


@BOTH
def test_seller_with_an_address_on_two_lines(bill: MadeBill) -> None:
    address = ("00073 Pretend Harbour,", "7 Invented Quay")
    name, _, *others = bill.seller
    seller = (name, *address, *others)
    fields = read_fields(vary(bill, seller=seller))

    assert fields["seller_name"] == "Lantern Signals Test Ltd."
    assert fields["seller_address"] == "\n".join(address)
    assert fields["seller_phone"] == "0073"


def test_seller_with_a_name_on_two_lines() -> None:
    name = ("Lantern Signals", "Test Ltd.")
    seller = (*name, *PLAIN.seller[1:])
    fields = read_fields(vary(PLAIN, seller=seller))

    assert fields["seller_name"] == "\n".join(name)
    assert fields["seller_address"] == PLAIN.seller[1]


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
        ("00619 Pretend Springs", "1205 Harbour Avenue", "Building C"),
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


@pytest.mark.parametrize("address", [("7 Invented Quay",), ("1205 Harbour Avenue", "Building C")])
def test_seller_without_a_name(address: tuple[str, ...]) -> None:
    """The town is not the name."""
    lines = ("00073 Pretend Harbour", *address, *PLAIN.seller[2:])

    leftovers = list_leftovers(vary(PLAIN, seller=lines))

    assert lines[0] in leftovers


@pytest.mark.parametrize("line", ["Harbour Branch Office", "19 Invented Road"])
def test_payer_with_another_line_below_the_name(line: str) -> None:
    """Only the town of the customer shows that the address starts below the name."""
    name, *address = PLAIN.payer

    leftovers = list_leftovers(vary(PLAIN, payer=(name, line, *address)))

    assert line in leftovers


def test_unusual_tax_number() -> None:
    bill = edit(PLAIN, PLAIN.seller[2], "Tax administration number: 0000073")

    assert list_warnings(bill) == ["unusual_number"]


@BOTH
def test_missing_parties(bill: MadeBill) -> None:
    empty = vary(bill, seller=(), brand="Customer", payer=(), buyer=())

    assert find_messages(read_complete(empty), "part_missing").endswith("for: seller, payer, buyer.")
