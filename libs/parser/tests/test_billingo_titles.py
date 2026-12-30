"""Tests of the title of billingo, which is the only text that says what kind of document it is."""

from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from billingo import PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary
from made_billingo import MadeRow

if TYPE_CHECKING:
    from collections.abc import Mapping

ISSUE, SUPPLY = PLAIN.left
NEGATIVE: Mapping[str, Any] = MappingProxyType(
    {
        "rows": (MadeRow(numbers=("-3 pcs", "2 717,35 Ft", "-8 152,05 Ft", "20%", "-9 782,46 Ft")),),
        "net_total": "-8 152 Ft",
        "rates": (("20% {rate_line}", "-1 630 Ft"),),
        "total": "-9 782 Ft",
        "large": "-9 782 Ft",
    }
)
PROFORMA: Mapping[str, Any] = MappingProxyType(
    {
        "title": "Proforma",
        "number": ("KIT / 000031",),
        "left": (("PROFORMA DATE:", ISSUE[1]), SUPPLY),
    }
)


@pytest.mark.parametrize("size", [18.6, 27.6])
@pytest.mark.parametrize(
    ("title", "kind"),
    [
        ("Invoice", "invoice"),
        ("Electronic invoice", "invoice"),
        ("Corrective invoice", "correction"),
        ("Electronic corrective invoice", "correction"),
    ],
)
def test_known_title_says_the_kind(title: str, kind: str, size: float) -> None:
    changed = vary(title=title, title_size=size)
    fields = read_fields(changed)

    assert (fields["title"], fields["kind"]) == (title, kind)
    assert not list_warnings(changed)


def test_proforma_is_no_invoice() -> None:
    changed = vary(**PROFORMA)
    fields = read_fields(changed)

    assert (fields["kind"], fields["invoice_number"]) == ("proforma", "KIT / 000031")
    assert fields["issue_date"] == "2031-02-04"
    assert not list_warnings(changed)


def test_correction_can_be_negative() -> None:
    changed = vary(title="Corrective invoice", **NEGATIVE)

    assert read_fields(changed)["items"][0]["quantity"] == "-3"
    assert not list_warnings(changed)


@pytest.mark.parametrize("title", ["Bill", "Invoice Canceled", "Copy of an invoice", "Proforma invoice", "CREDIT NOTE"])
@pytest.mark.parametrize("changes", [{}, {"number": ("KIT / 000031",)}, NEGATIVE])
def test_other_title_leaves_the_kind_empty(title: str, changes: Mapping[str, Any]) -> None:
    changed = vary(title=title, **changes)
    fields = read_fields(changed)

    assert fields["title"] == title
    assert "kind" not in fields
    assert list_warnings(changed) == ["unknown_kind"]


@pytest.mark.parametrize(
    "changes",
    [
        {"number": ("KIT / 000031",)},
        {"left": PROFORMA["left"]},
        {**PROFORMA, "number": PLAIN.number},
        {**PROFORMA, "left": PLAIN.left},
        {"title": "Corrective invoice", "left": PROFORMA["left"]},
        NEGATIVE,
        {**PROFORMA, **NEGATIVE},
    ],
)
def test_contradiction_is_a_warning(changes: Mapping[str, Any]) -> None:
    changed = vary(**changes)

    plain = read_fields(vary(title=changed.title))
    assert read_fields(changed)["kind"] == plain["kind"]
    assert list_warnings(changed) == ["contradictory_kind"]


@pytest.mark.parametrize("printed", ["KIT-2031-31", "2031-000031", "31", "KIT / 000031", "KIT/31"])
def test_number_is_read(printed: str) -> None:
    assert read_fields(vary(number=(printed,)))["invoice_number"] == printed


@pytest.mark.parametrize(
    "printed", ["Paid", "KIT-31 Paid", "KIT-31 88", "2031. 02. 03.", "2031-02-03", "KIT / 7", "7: 8"]
)
def test_number_with_another_text_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(number=(printed,))) == [printed]


def test_long_number_goes_on() -> None:
    first, second = f"KIT-2031-{'31' * 14}", "3131"
    fields = read_fields(vary(number=(first, second)))

    assert fields["invoice_number"] == first + second


def test_number_that_wraps_at_its_hyphen_gets_no_gap() -> None:
    first, second = f"KIT-{'31' * 16}-", "33333333-31"
    fields = read_fields(vary(number=(first, second)))

    assert fields["invoice_number"] == first + second


def test_hyphen_before_a_free_space_is_a_leftover() -> None:
    assert list_leftovers(vary(number=("KIT-2031-", "31"))) == ["KIT-2031-", "31"]


def test_word_below_a_long_number_is_a_leftover() -> None:
    number = f"KIT-2031-{'31' * 14}"

    assert list_leftovers(vary(number=(number, "Paid"))) == [number, "Paid"]


def test_unknown_kind_names_the_field() -> None:
    warnings = read_complete(vary(title="Bill")).warnings

    message = warnings[0].message
    assert "so `kind` is empty; it may be" in message
    assert "a cancellation or an advance invoice" in message


def test_text_below_a_short_number_is_a_leftover() -> None:
    assert list_leftovers(vary(number=("KIT-2031-31", "7"))) == ["KIT-2031-31", "7"]


@pytest.mark.parametrize(
    ("line", "other"),
    [
        ("Based on proforma KIT-7", "KIT-7"),
        ("Based on proforma KIT / 000007", "KIT / 000007"),
        ("Reference invoice number: KIT-2031-7", "KIT-2031-7"),
    ],
)
def test_number_of_another_document_has_a_field(line: str, other: str) -> None:
    changed = vary(comment=(line, "Fly it."))
    fields = read_fields(changed)

    assert (fields["other_document_number"], fields["comment"]) == (other, "Fly it.")
    assert not list_warnings(changed)


@pytest.mark.parametrize("words", ["Based on proforma", "Reference invoice number:"])
def test_text_that_touches_another_number(words: str) -> None:
    changed = vary(comment=(f"{words} KIT-7PAID",))

    assert read_fields(changed)["other_document_number"] == "KIT-7PAID"
    assert list_warnings(changed) == ["unusual_number"]


@pytest.mark.parametrize("line", ["Based on proforma Paid", "Based on proforma KIT-7 Paid", "See KIT-2031-7"])
def test_other_first_line_is_a_comment(line: str) -> None:
    fields = read_fields(vary(comment=(line,)))

    assert fields["comment"] == line
    assert "other_document_number" not in fields


@pytest.mark.parametrize(
    ("length", "ending"),
    [
        (45, ""),
        (50, "3131"),
    ],
)
def test_long_reference_is_below_its_wording(length: int, ending: str) -> None:
    number = "K" + "31" * length
    lines = filter(None, ("Reference invoice number:", number, ending, "Fly it."))
    fields = read_fields(vary(comment=tuple(lines)))

    assert fields["other_document_number"] == number + ending
    assert fields["comment"] == "Fly it."


def test_number_below_a_short_reference_is_a_leftover() -> None:
    wording = "Reference invoice number:"

    assert wording in list_leftovers(vary(comment=(wording, "KIT-2031-7")))


def test_reference_without_a_number_is_a_leftover() -> None:
    line = "Reference invoice number: Paid"

    assert line in list_leftovers(vary(comment=(line,)))
