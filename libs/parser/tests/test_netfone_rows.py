"""Checks that each item of Invoice / Netfone gets its own contract, phone number and group, or none."""

from types import MappingProxyType

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_netfone import ITEM, ROWS, MadeBill, MadeRow, make_bill
from netfone import (
    BOTH,
    PLAIN,
    change_cells,
    change_name,
    find_messages,
    leave_out,
    list_fields,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
)

type Place = tuple[str | None, ...]

# The rows whose loss is noticed.
TOLD = (0, 1, 2, 3, 5, *range(6, 15))
BETWEEN = (
    (6, 7),
    (6, 7, 8),
    (10, 11, 12),
    (11, 12),
)
ORDERS = (
    (1,),
    (1, 2),
    (2, 3),
    (1, 3),
    (1, 3, 2),
    (1, 2, 3, 3),
    (3, 2, 1),
)
SECTIONS = ((1, 7), (0, 12), (6, 10))
UNCLEAR = ("20|2 pcs|150|300|60", "20||150|300|60|360", "20|2 pcs|150|3OO|60|360")
NAMES = ("contract_number", "phone_number", "group")
# What belongs to each item of the document.
PLACES = MappingProxyType(
    {
        "Spare headset": ("LF-501", "000000501", "Equipment"),
        "Swedish interpreter": ("LF-501", "000000501", "Calls"),
        "Danish interpreter": ("LF-501", "000000502", "Calls"),
        "Returned deposit": ("LF-502", None, None),
    }
)


def list_places(answer: Complete | Incomplete) -> dict[str, Place]:
    items = list_fields(answer).get("items", ())
    places = [tuple(map(item.get, NAMES)) for item in items]
    names = [item["description"] for item in items]
    return dict(zip(names, places, strict=True))


def assert_nothing_wrong(answer: Complete | Incomplete) -> None:
    """Expects that an item has its own numbers or an empty field, but never those of another one."""
    places = list_places(answer)
    for name, found in places.items():
        known = {None, *PLACES[name]}
        assert set(found) <= known, places


@BOTH
def test_every_item_has_its_place(bill: MadeBill) -> None:
    assert list_places(read_complete(bill)) == PLACES


@BOTH
@pytest.mark.parametrize("place", range(1, len(ROWS)))
def test_page_can_break_before_any_row(bill: MadeBill, place: int) -> None:
    broken = vary(bill, breaks=(place,))

    assert read_fields(broken) == read_fields(bill)


@BOTH
@pytest.mark.parametrize("place", TOLD)
def test_missing_row_gives_no_wrong_number(bill: MadeBill, place: int) -> None:
    assert_nothing_wrong(read_incomplete(leave_out(bill, place)))


@BOTH
@pytest.mark.parametrize("places", BETWEEN)
def test_missing_rows_between_two_sections(bill: MadeBill, places: tuple[int, ...]) -> None:
    assert_nothing_wrong(read_incomplete(leave_out(bill, *places)))


@BOTH
@pytest.mark.parametrize("places", SECTIONS)
def test_exchanged_numbers_are_left(bill: MadeBill, places: tuple[int, int]) -> None:
    first, second = places
    changed = change_name(bill, first, bill.rows[second].name)
    exchanged = change_name(changed, second, bill.rows[first].name)

    assert_nothing_wrong(read_incomplete(exchanged))


@BOTH
@pytest.mark.parametrize("place", [1, 6, 12, 14])
@pytest.mark.parametrize("form", ["5{}", "{}7", "PAID{}"])
def test_something_touches_the_number_of_a_section(bill: MadeBill, place: int, form: str) -> None:
    name = bill.rows[place].name
    number = "LF-502" if "LF-502" in name else "000000501"
    touched = name.replace(number, form.format(number))

    assert_nothing_wrong(read_incomplete(change_name(bill, place, touched)))


@BOTH
@pytest.mark.parametrize("order", ORDERS)
def test_missing_and_moved_pages(bill: MadeBill, order: tuple[int, ...]) -> None:
    pdf = make_bill(vary(bill, breaks=(7, 12)), order)

    answer = parse_as(Incomplete, pdf, SHIPPED_LIBRARY)

    assert find_messages(answer, "pages_doubtful")
    assert_nothing_wrong(answer)


@BOTH
def test_long_description(bill: MadeBill) -> None:
    lines = "Swedish interpreter for guided tours of the old harbour and|lighthouse tours"
    fields = read_fields(change_name(bill, 5, lines))

    descriptions = [item["description"] for item in fields["items"]]
    assert lines.replace("|", "\n") in descriptions


@BOTH
def test_long_description_that_just_fills_the_column(bill: MadeBill) -> None:
    # The next word would need 0.3 points more than the column of the parser has, and that of the bill is narrower.
    lines = "Swedish interpreter for tours of the old lamp shop small|harbour"
    fields = read_fields(change_name(bill, 5, lines))

    descriptions = [item["description"] for item in fields["items"]]
    assert lines.replace("|", "\n") in descriptions


@BOTH
@pytest.mark.parametrize("group", [2, 8])
def test_missing_group_at_a_page_break(bill: MadeBill, group: int) -> None:
    rows = leave_out(bill, group)
    broken = vary(rows, breaks=(group,))

    assert "group_missing" in list_warnings(broken)


def test_line_that_had_room_is_no_description() -> None:
    changed = change_name(PLAIN, 5, "Swedish interpreter|Danish calls")

    assert "Danish calls" in list_leftovers(changed)


@BOTH
def test_line_at_an_unusual_place(bill: MadeBill) -> None:
    rows = list(bill.rows)
    rows.insert(4, MadeRow(ITEM, "Greek interpreter"))

    assert "Greek interpreter" in list_leftovers(vary(bill, rows=tuple(rows)))


@pytest.mark.parametrize("name", ["Total", "Payment due"])
def test_label_is_no_group(name: str) -> None:
    assert name in list_leftovers(change_name(PLAIN, 4, name))


@BOTH
@pytest.mark.parametrize("text", ["Cancelled", "This invoice is void"])
def test_words_about_the_state(bill: MadeBill, text: str) -> None:
    contract = bill.rows[0].name.replace("Reading room", text)

    assert list_warnings(change_name(bill, 0, contract)) == ["unknown_message"]
    assert list_warnings(change_name(bill, 4, text)) == ["unknown_message"]


@pytest.mark.parametrize("number", ["31.12.2031", "12-31-2031"])
def test_date_is_no_contract_number(number: str) -> None:
    heading = f"Contract {number}"
    bill = change_name(PLAIN, 12, heading)
    changed = change_name(bill, 14, f"{heading} total")

    assert heading in list_leftovers(changed)


@BOTH
@pytest.mark.parametrize("cells", UNCLEAR)
def test_item_with_an_unclear_number_is_left(bill: MadeBill, cells: str) -> None:
    left = list_leftovers(change_cells(bill, 3, cells))

    assert "Spare headset" in left


def test_unread_subtotal_leaves_the_number() -> None:
    answer = read_incomplete(change_cells(PLAIN, 6, "442|88,4|S30,4"))
    phones = list_fields(answer)["phone_numbers"]

    assert [phone["number"] for phone in phones] == ["000000502"]
    assert_nothing_wrong(answer)
