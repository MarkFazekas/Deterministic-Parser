"""Tests of the seller and the buyer of Invoice / Wise Classic, with made-up invoices."""

from dataclasses import replace

from wise_classic import PLAIN, list_leftovers, read_complete, read_fields


def test_address_without_a_name() -> None:
    fields = read_fields(replace(PLAIN, name=()))

    assert fields["seller_name"] is None
    assert fields["seller_address"] == "1 Example Street\nSample City"


def test_name_without_an_address() -> None:
    changed = replace(PLAIN, address=(), contacts=())

    assert read_fields(changed)["seller_name"] == "Sample Seller LLC"


def test_large_text_at_another_place_than_the_name() -> None:
    extra = (70, 120, "Paid", 24)
    nameless = replace(PLAIN, name=(), address=(), contacts=())
    changed = replace(nameless, extra=(extra,))

    assert list_leftovers(changed) == ["Paid"]


def test_long_address_moves_the_buyer() -> None:
    address = tuple(f"Address line {number}" for number in range(1, 8))
    fields = read_fields(replace(PLAIN, address=address))

    assert fields["seller_address"] == "\n".join(address)
    assert fields["buyer"] == "Sample Buyer Inc.\n2 Example Street"


def test_long_buyer_moves_the_table_to_the_next_page() -> None:
    lines = tuple(f"Buyer line {number}" for number in range(1, 34))
    changed = replace(PLAIN, buyer=("BILLED TO", *lines, None, "Last line"))

    buyer = "\n".join(lines)
    assert read_fields(changed)["buyer"] == f"{buyer}\nLast line"


def test_text_on_the_page_after_a_short_buyer() -> None:
    buyer = (*PLAIN.buyer, None, "Copy")
    changed = replace(PLAIN, buyer=buyer, room=40)

    assert list_leftovers(changed) == ["Copy"]


def test_missing_first_page_is_a_warning() -> None:
    changed = replace(PLAIN, name=(), address=(), contacts=(), buyer=())
    codes = [warning.code for warning in read_complete(changed).warnings]

    assert "part_missing" in codes
