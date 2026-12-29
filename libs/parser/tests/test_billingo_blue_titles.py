"""Tests of the title in the blue design of billingo, which is the only text that says what kind of document it is."""

from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from billingo_blue import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo_blue import MadeRow

if TYPE_CHECKING:
    from collections.abc import Mapping

ISSUE, SUPPLY, DUE, METHOD = PLAIN.details
NEGATIVE: Mapping[str, Any] = MappingProxyType(
    {
        "rows": (MadeRow(numbers=("-4 pcs", "1 819 Ft", "-7 276 Ft", "15%", "-8 367 Ft")),),
        "net_total": "-7 276 Ft",
        "rates": (("15% {rate_line}", "-1 091 Ft"),),
        "total": "-8 367 Ft",
    }
)
PROFORMA: Mapping[str, Any] = MappingProxyType(
    {
        "title": "PROFORMA",
        "number": ("LAN / 000017",),
        "details": (("PROFORMA DATE:", "2032. 01. 17."), SUPPLY, DUE, METHOD),
    }
)


def test_proforma_is_no_invoice() -> None:
    changed = vary(**PROFORMA)
    fields = read_fields(changed)

    assert (fields["title"], fields["kind"]) == ("PROFORMA", "proforma")
    assert fields["invoice_number"] == "LAN / 000017"
    assert fields["issue_date"] == "2032-01-17"
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "title", ["INVOICE", "Electronic invoice", "ELECTRONIC INVOICE CANCELED", "CORRECTIVE INVOICE", "CREDIT NOTE"]
)
@pytest.mark.parametrize("changes", [{}, {"number": ("LAN / 000017",)}, NEGATIVE])
def test_other_title_leaves_the_kind_empty(title: str, changes: Mapping[str, Any]) -> None:
    changed = vary(title=title, **changes)
    fields = read_fields(changed)

    assert fields["title"] == title
    assert "kind" not in fields
    assert list_warnings(changed) == ["unknown_kind"]


@pytest.mark.parametrize(
    "changes",
    [
        {"number": ("LAN / 000017",)},
        {"details": PROFORMA["details"]},
        {**PROFORMA, "number": PLAIN.number},
        {**PROFORMA, "details": PLAIN.details},
        NEGATIVE,
        {**PROFORMA, **NEGATIVE},
    ],
)
def test_contradiction_is_a_warning(changes: Mapping[str, Any]) -> None:
    changed = vary(**changes)

    plain = read_fields(vary(title=changed.title))
    assert read_fields(changed)["kind"] == plain["kind"]
    assert list_warnings(changed) == ["contradictory_kind"]


@pytest.mark.parametrize("printed", ["LAN-2032-17", "2032-000017", "17", "LAN / 2032-000017", "LAN/17"])
def test_number_is_read(printed: str) -> None:
    changed = vary(number=(printed,))

    assert read_fields(changed)["invoice_number"] == printed
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    "printed",
    ["Paid", "LAN-17 Paid", "LAN-17 88", "LAN-17Paid", "2032. 01. 15.", "2032-01-15", "LAN / 7", "7: 8"],
)
def test_number_with_another_text_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(number=(printed,))) == [printed]


@pytest.mark.parametrize(
    ("has_logo", "count"),
    [
        (False, 32),
        (True, 15),
    ],
)
def test_long_number_goes_on(*, has_logo: bool, count: int) -> None:
    first, second = f"LAN-2032-{'17' * count}", "1717"
    fields = read_fields(vary(number=(first, second), has_logo=has_logo))

    assert fields["invoice_number"] == first + second


def test_line_that_is_full_only_beside_a_logo() -> None:
    first, second = f"LAN-2032-{'17' * 15}", "1717"

    assert list_leftovers(vary(number=(first, second))) == [first, second]


def test_hyphen_before_a_free_space_is_a_leftover() -> None:
    assert list_leftovers(vary(number=("LAN-2032-", "17"))) == ["LAN-2032-", "17"]


def test_text_below_a_number_is_a_leftover() -> None:
    long = f"LAN-2032-{'17' * 32}"

    assert list_leftovers(vary(number=("LAN-2032-17", "7"))) == ["LAN-2032-17", "7"]
    assert list_leftovers(vary(number=(long, "Paid"))) == [long, "Paid"]


def test_unknown_kind_names_the_field() -> None:
    message = read_complete(vary(title="BILL")).warnings[0].message

    assert "so `kind` is empty; it may be" in message
    assert "a cancellation or an advance invoice" in message
