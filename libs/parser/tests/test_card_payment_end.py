"""Tests of the end of Transaction statement / Card Payment: contacts, legal text, copyright line and page numbers."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from card_payment import PLAIN, leave_out, list_leftovers, read_texts, vary
from checks import only, parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete
from made_statements import LEGAL_TEXT, PAGE_BREAK, SMALL, USUAL, ExtraText, MadeStatement, make_statement

if TYPE_CHECKING:
    from collections.abc import Mapping

LEGAL = "Brightwater Test is an invented bank.\nIt keeps no money.\nIts rules are made up."
TEXTS: Mapping[str, str] = MappingProxyType(
    {
        "copyright": "(c) 2031 Brightwater Test",
        "page_numbers": "Page 1 of 1",
        "contacts": "Call us\n+00 555 0199",
        "legal_notice": LEGAL,
    }
)
FULL_PAGE = ("Three.",) * 117
LONG_LEGAL = "\n".join(("One.", "Two.", *FULL_PAGE, "Four."))
BROKEN = ("One.", "Two.", PAGE_BREAK, *FULL_PAGE, PAGE_BREAK, "Four.")
WIDE = "+00 555 0199 and all other numbers x"
WIDER = f"{WIDE} and more"
BOTH = ("contacts", "legal_notice")


@pytest.mark.parametrize("has_qr", [False, True])
@pytest.mark.parametrize("missing", [(), ("contacts",), ("legal_notice",), BOTH])
def test_contacts_beside_the_legal_text(*, has_qr: bool, missing: tuple[str, ...]) -> None:
    contacts = () if "contacts" in missing else PLAIN.contacts
    legal_text = () if "legal_notice" in missing else LEGAL_TEXT
    changed = vary(has_qr=has_qr, contacts=contacts, legal_text=legal_text)

    assert read_texts(changed) == leave_out(TEXTS, missing)


@pytest.mark.parametrize("contacts", [PLAIN.contacts, ()], ids=["with contacts", "without"])
def test_legal_text_over_several_pages(contacts: tuple[tuple[str, float], ...]) -> None:
    texts = read_texts(vary(legal_text=BROKEN, contacts=contacts))

    assert texts["legal_notice"] == LONG_LEGAL
    assert texts["page_numbers"] == "Page 1 of 3\nPage 2 of 3\nPage 3 of 3"
    assert texts["copyright"] == TEXTS["copyright"]


def test_legal_text_does_not_go_on_after_room() -> None:
    changed = vary(legal_text=("One.", PAGE_BREAK, "Two.", PAGE_BREAK, "Three."), contacts=())

    assert list_leftovers(changed) == ["One.", "Two.", "Three."]


def test_legal_text_that_starts_on_the_next_page() -> None:
    changed = vary(contacts=(), legal_text=(PAGE_BREAK, "Paid"))
    # A long address moves the table to the end of the page.
    full = replace(changed, address=("7 Fictional Road",) * 39)

    assert read_texts(full)["legal_notice"] == "Paid"
    assert list_leftovers(changed) == ["Paid"]


def test_page_number_with_another_wording() -> None:
    assert read_texts(vary(page_number="Sheet {page} / {count}"))["page_numbers"] == "Sheet 1 / 1"


def test_statement_without_a_copyright_line() -> None:
    assert "copyright" not in read_texts(vary(copyright_line=""))


@pytest.mark.parametrize(
    ("changed", "leftovers"),
    [
        (vary(contacts=(("Call us", USUAL), (WIDE, SMALL))), [WIDE]),
        (
            vary(legal_text=(), contacts=(("Call us", USUAL), (WIDER, SMALL))),
            [WIDER],
        ),
    ],
    ids=["touches the legal text", "is wider than its column"],
)
def test_long_contact_is_a_leftover(changed: MadeStatement, leftovers: list[str]) -> None:
    assert list_leftovers(changed) == leftovers


@pytest.mark.parametrize(
    "extra",
    [
        (39.7, 500, "Balance 5.00 EUR", USUAL),
        (39.7, 764, "Small print", SMALL),
        (76.5, 740, "Small print", SMALL),
        (39.7, 790, "(c) 2031 Brightwater Test and", USUAL),
        (39.7, 795, "Small print", SMALL),
    ],
    ids=["far above", "without the image", "above the image", "start of the copyright line", "at the copyright line"],
)
def test_other_text_is_not_taken_for_contacts(extra: ExtraText) -> None:
    changed = vary(contacts=(), legal_text=(), extra=(extra,))

    assert list_leftovers(changed) == [extra[2]]


def test_other_text_above_the_contacts() -> None:
    extra = (39.7, 500, "Balance 5.00 EUR", USUAL)
    leftovers = list_leftovers(vary(extra=(extra,)))

    # Nobody can tell which of the texts are the contacts.
    assert leftovers[0] == "Balance 5.00 EUR"
    assert "Call us" in leftovers


def test_indented_legal_text_is_a_leftover() -> None:
    extra = (160, 782.8, "Indented", SMALL)

    assert "Indented" in " ".join(list_leftovers(vary(extra=(extra,))))


def test_links_are_listed() -> None:
    place = b"/Rect [150 50 200 60]"
    annotation = b"/Annots [<< /Subtype /Link %b /A << /S /URI /URI (https://bank.example/) >> >>]" % place
    pdf = make_statement(PLAIN, page=annotation)

    link = only(parse_as(Complete, pdf, SHIPPED_LIBRARY).links)

    assert (link.page, link.url) == (1, "https://bank.example/")
