"""Tests of the title of szamlazz-hu, which is the only text that says what kind of document it is."""

from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from checks import only
from made_szamlazz_hu import MadeInvoice, MadeRow
from szamlazz_hu import list_leftovers, list_warnings, read_complete, read_fields, vary

if TYPE_CHECKING:
    from collections.abc import Mapping

OTHER = "LAN-2031-7"
CREDIT: Mapping[str, Any] = MappingProxyType(
    {
        "rows": (MadeRow(numbers=("-2 pcs", "1 370", "-2 740", "20%", "-548", "-3 288")),),
        "sums": ("-2 740", "-548", "-3 288"),
        "rates": (("{rate_line} 20 %:", "-548"),),
        "total": "-3 288 Ft",
    }
)
PROFORMA = vary(
    title=("PROFORMA",),
    number=("{number} D-LAN-31",),
    words={"signature": "The proforma is valid without signature and stamp!"},
)


def read_kind(invoice: MadeInvoice) -> tuple[str | None, str | None]:
    """Returns the kind and the number of the other document."""
    fields = read_fields(invoice)
    return fields.get("kind"), fields.get("other_document_number")


@pytest.mark.parametrize(
    ("title", "kind", "other"),
    [
        (("INVOICE",), "invoice", None),
        (("ELECTRONIC INVOICE",), "invoice", None),
        (("INVOICE BASED ON PROFORMA D-LAN-7",), "invoice", "D-LAN-7"),
        # A long title goes on on the next line.
        (("INVOICE BASED ON", "PROFORMA D-LAN-7"), "invoice", "D-LAN-7"),
        (("ADVANCE INVOICE",), "advance invoice", None),
        ((f"FINAL INVOICE {OTHER}",), "final invoice", OTHER),
    ],
)
def test_known_title_says_the_kind(title: tuple[str, ...], kind: str, other: str | None) -> None:
    changed = vary(title=title)

    assert read_kind(changed) == (kind, other)
    assert read_fields(changed)["title"] == "\n".join(title)
    assert not list_warnings(changed)


@pytest.mark.parametrize(
    ("start", "end"), [("D-", "LANTERN-WORKS-731"), ("D-LANTERN-", "WORKS-731"), ("D-LANTERN-WORKS-", "731")]
)
def test_other_number_can_be_broken_at_a_hyphen(start: str, end: str) -> None:
    title = (f"INVOICE BASED ON PROFORMA {start}", end)
    changed = vary(title=title)

    assert read_kind(changed) == ("invoice", "D-LANTERN-WORKS-731")
    assert read_fields(changed)["title"] == "\n".join(title)
    assert not list_warnings(changed)


def test_hyphen_between_words_is_no_break() -> None:
    assert read_kind(vary(title=("INVOICE -", OTHER))) == (None, OTHER)


def test_credit_note_has_the_other_number() -> None:
    changed = vary(title=(f"CREDIT NOTE {OTHER}",), **CREDIT)

    assert read_kind(changed) == ("credit note", OTHER)
    assert not list_warnings(changed)


def test_proforma_is_no_invoice() -> None:
    assert read_kind(PROFORMA) == ("proforma", None)
    assert not list_warnings(PROFORMA)


@pytest.mark.parametrize(
    ("title", "other"),
    [
        ("BILL", None),
        # Each of these has the word of another kind in it.
        ("INVOICE Canceled", None),
        ("COPY OF AN INVOICE", None),
        ("invoice", None),
        ("PROFORMA FOR AN ADVANCE", None),
        (f"INVOICE {OTHER}", OTHER),
        (f"PROFORMA {OTHER}", OTHER),
        (f"INVOICE BASED ON PROFORMA {OTHER} D-LAN-8", None),
        ("INVOICE 2031.02.03.", None),
    ],
)
def test_other_title_leaves_the_kind_empty(title: str, other: str | None) -> None:
    changed = vary(title=(title,))

    assert read_kind(changed) == (None, other)
    assert read_fields(changed)["title"] == title
    message = only(read_complete(changed).warnings).message
    assert message.endswith("so `kind` is empty; it may be a proforma or a credit note.")


@pytest.mark.parametrize("number", ["D-LAN-31", "LAN-2031-31"])
@pytest.mark.parametrize("amounts", [{}, CREDIT])
def test_nothing_else_says_the_kind(number: str, amounts: Mapping[str, Any]) -> None:
    printed = f"{{number}} {number}"
    changed = vary(title=("BILL",), number=(printed,), **amounts)

    assert read_kind(changed) == (None, None)


@pytest.mark.parametrize(
    "changes",
    [
        {"number": ("{number} D-LAN-31",)},
        {"words": {"signature": "The proforma is valid without signature and stamp!"}},
        {"title": ("PROFORMA",), "number": ("{number} D-LAN-31",)},
        {"title": (f"CREDIT NOTE {OTHER}",)},
        CREDIT,
    ],
)
def test_contradiction_is_a_warning(changes: Mapping[str, Any]) -> None:
    changed = vary(**changes)
    expected = read_fields(vary(title=changed.title))["kind"]

    assert read_fields(changed)["kind"] == expected
    assert list_warnings(changed) == ["contradictory_kind"]


def test_number_with_a_letter_before_it_is_no_proforma() -> None:
    assert not list_warnings(vary(number=("{number} E-2031-31",)))


def test_sentence_of_an_electronic_document_is_known() -> None:
    sentence = "This is an electronic invoice."

    fields = read_fields(vary(sentence=sentence))

    assert fields.pop("electronic_note") == sentence
    assert fields == read_fields(vary())
    assert list_leftovers(vary(sentence="Paid")) == ["Paid"]


@pytest.mark.parametrize("printed", ["Paid", "L-31 Paid", "L-31 88", "2031.02.03.", "L-31 Date of issue:"])
def test_number_with_another_text_is_a_leftover(printed: str) -> None:
    changed = vary(number=(f"{{number}} {printed}",))

    assert list_leftovers(changed) == [f"Number: {printed}"]
