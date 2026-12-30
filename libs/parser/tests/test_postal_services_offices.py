"""Tests of the two tables of post offices of Invoice / Postal Services."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete
from made_postal_services import Drawn, MadeInvoice, make_invoice
from postal_services import (
    BOTH,
    FOREIGN,
    PLAIN,
    change_cell,
    change_row,
    find_top,
    is_noticed,
    list_leftovers,
    list_messages,
    list_warnings,
    read_complete,
    read_fields,
)

if TYPE_CHECKING:
    from collections.abc import Iterator


@BOTH
@pytest.mark.parametrize("place", [0, 1])
def test_office_in_one_table(invoice: MadeInvoice, place: int) -> None:
    changed = replace(invoice, offices=(invoice.offices[place],))

    assert is_noticed(changed)
    assert invoice is FOREIGN or "offices_differ" in list_warnings(changed)


def test_office_in_one_table_with_right_sums() -> None:
    """Another name at the same amounts is no wrong sum."""
    changed = change_row(PLAIN, "offices", 1, 1, "Mock Mill")

    messages = list_messages(changed, "offices_differ")
    assert messages == [
        'The post office "Mock Mill" is only in the first table of the post offices.',
        'The post office "Mock Pier" is only in the second table of the post offices.',
    ]


@BOTH
def test_order_of_the_offices(invoice: MadeInvoice) -> None:
    first, second = invoice.offices
    changed = replace(invoice, offices=(second, first))

    assert not list_warnings(changed)
    names = [office["name"] for office in read_fields(changed)["offices"]]
    assert names == ["Mock Pier", "Kite Harbour"]


def rename(invoice: MadeInvoice, name: str, behind: str = "") -> MadeInvoice:
    """Gives the first post office another name in both tables. Something else than the date can stand behind it."""
    first, *others = invoice.offices
    *days, last = invoice.days
    office = change_cell(first, 1, name)
    if behind:
        office = change_cell(office, 2, behind)
    days.append(change_cell(last, 1, name))
    return replace(invoice, offices=(office, *others), days=tuple(days))


@BOTH
def test_offices_with_the_same_name(invoice: MadeInvoice) -> None:
    changed = rename(invoice, "Mock Pier")

    assert not list_warnings(changed)
    assert is_noticed(change_row(changed, "offices", 1, 4, "6.195"))


@BOTH
def test_name_and_date_in_one_text(invoice: MadeInvoice) -> None:
    """This name nearly reaches the date, so that both are one piece of text."""
    name = "Kite Harbour Mock Port"
    changed = rename(invoice, name)

    office, _ = read_fields(changed)["offices"]
    assert (office["name"], office["period_start"]) == (name, "2031-05-01")
    assert not list_warnings(changed)


@BOTH
@pytest.mark.parametrize("behind", ["2031.05.33", "Pier 2031.05.01", "2031.05.01 Paid", "2031.05"])
def test_name_and_something_else_in_one_text(invoice: MadeInvoice, behind: str) -> None:
    assert is_noticed(rename(invoice, "Kite Harbour Mock Port", behind))


def test_name_that_touches_the_date() -> None:
    """Nothing proves where the name ends."""
    assert "Pretend Lighthouse End2031.05.01" in list_leftovers(rename(PLAIN, "Pretend Lighthouse End"))


@BOTH
def test_name_that_is_cut_off(invoice: MadeInvoice) -> None:
    changed = rename(invoice, "Kite Harbour Mock Po")

    office, _ = read_fields(changed)["offices"]
    assert office["name"] == "Kite Harbour Mock Po"
    assert not list_warnings(changed)


@BOTH
@pytest.mark.parametrize("day", ["2031.04.30", "2031.06.01"])
def test_day_outside_the_period(invoice: MadeInvoice, day: str) -> None:
    assert is_noticed(change_row(invoice, "days", 0, 4, day))


@BOTH
def test_period_that_is_too_long(invoice: MadeInvoice) -> None:
    for column, text in ((2, "1031.05.01"), (3, "7031.05.31")):
        changed = change_row(invoice, "offices", 0, column, text)

        assert is_noticed(changed)
        assert invoice is FOREIGN or len(list_messages(changed, "dates_doubtful")) == 1


@BOTH
@pytest.mark.parametrize("distance", [12.75, 14.25])
def test_first_day_is_nearer_to_its_header(invoice: MadeInvoice, distance: float) -> None:
    """The browser moves each row to a whole pixel, which can make this distance smaller than the others."""
    up = 14 - distance

    def lift(drawn: list[Drawn]) -> Iterator[Drawn]:  # noqa: WPS430 -- it needs the distance
        top = find_top(invoice, "day_label_end") + 1
        for text in drawn:
            is_below = text.page == 2 and top < text.top < 750
            yield text._replace(top=text.top - up) if is_below else text

    answer = parse_as(Complete, make_invoice(invoice, lift), SHIPPED_LIBRARY)

    assert answer.data == read_complete(invoice).data


@BOTH
def test_period_that_ends_before_it_starts(invoice: MadeInvoice) -> None:
    assert is_noticed(change_row(invoice, "offices", 0, 3, "2031.04.30"))


def test_agreement_of_an_office() -> None:
    offices = tuple(change_cell(row, 0, "880418") for row in PLAIN.offices)
    days = tuple(row.replace("880417", "880418") for row in PLAIN.days)

    changed = replace(PLAIN, offices=offices, days=days)
    assert "contradictory_number" in list_warnings(changed)
