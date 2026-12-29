"""Tests of the words about the state of a document, such as "void", in the schemas that share them."""

from typing import TYPE_CHECKING

import alza
import billsoft
import billzone
import made_alza
import made_billsoft
import made_billzone
import made_online_invoices
import made_szamlazz_hu
import nav_online
import pytest
import szamlazz_hu
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete
from deterministic_parser.schemas.invoice.billzone.v0001 import labels as billzone_labels
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001 import labels as szamlazz_labels
from deterministic_parser.schemas.status_words import IN_FILE

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from deterministic_parser.schemas.languages import Languages

    Make = Callable[[str], Iterator[bytes]]

MESSAGE = "unknown_message"


def make_szamlazz(**changes: object) -> bytes:
    return made_szamlazz_hu.make_invoice(szamlazz_hu.vary(**changes))


def make_nav(**changes: object) -> bytes:
    return made_online_invoices.make_invoice(nav_online.vary(**changes))


def make_billsoft(**changes: object) -> bytes:
    return made_billsoft.make_invoice(billsoft.vary(billsoft.PLAIN, **changes))


def make_alza(**changes: object) -> bytes:
    return made_alza.make_invoice(alza.vary(**changes))


def make_billzone(**changes: object) -> bytes:
    return made_billzone.make_invoice(billzone.vary(**changes))


def list_warnings(pdf: bytes) -> list[str]:
    return [warning.code for warning in parse_as(Complete, pdf, SHIPPED_LIBRARY).warnings]


def vary_szamlazz(state: str) -> Iterator[bytes]:
    name, address, tax = szamlazz_hu.PLAIN.seller
    _, *details = szamlazz_hu.PLAIN.details
    _, *account = szamlazz_hu.PLAIN.bank
    row = made_szamlazz_hu.MadeRow(note=(state,))
    yield make_szamlazz(seller=(name, address, state, tax))
    yield make_szamlazz(buyer=(state, address))
    yield make_szamlazz(details=(("{method}", (state,)), *details))
    yield make_szamlazz(bank=(f"{{bank}} {state}", *account))
    yield make_szamlazz(contacts=(f"{{mail}} {state}",))
    yield make_szamlazz(comment=("One.", state))
    yield make_szamlazz(note=state)
    yield make_szamlazz(rows=(row, made_szamlazz_hu.CODE_ROW))


def vary_nav(state: str) -> Iterator[bytes]:
    plain = nav_online.PLAIN
    _, *terms = plain.terms
    jug, vase = plain.items
    yield make_nav(seller=(*plain.seller, state))
    yield make_nav(buyer=(f"Buyer: {state}", "31 Pretend Road"))
    yield make_nav(terms=(f"Payment via: {state}", *terms))
    yield make_nav(items=(jug._replace(details=(state,)), vase))


def vary_billsoft(state: str) -> Iterator[bytes]:
    plain = billsoft.PLAIN
    tax, _, email = plain.seller_details
    _, *terms = plain.term_cells
    account = f"Bank account number: 00000000-00000081-00000000 ({state})"
    spout = billsoft.SPOUT._replace(notes=(state,))
    yield make_billsoft(seller_names=(state,))
    yield make_billsoft(buyer_address=(*plain.buyer_address, state))
    yield make_billsoft(seller_details=(tax, account, email))
    yield make_billsoft(term_cells=(state, *terms))
    yield make_billsoft(items=(billsoft.KETTLE, spout))
    yield make_billsoft(program_note=state)


def vary_alza(state: str) -> Iterator[bytes]:
    plain = alza.PLAIN
    yield make_alza(seller=state)
    yield make_alza(buyer=(state,))
    yield make_alza(address=(state,))
    yield make_alza(place=("00731", state))
    yield make_alza(dates=alza.change_pair(plain.dates, "method", state))
    yield make_alza(details=alza.change_pair(plain.details, "bank_name", state))
    yield make_alza(advertisement=("Kite day", state))
    yield make_alza(terms=(*plain.terms, state))


def vary_billzone(state: str) -> Iterator[bytes]:
    plain = billzone.PLAIN
    _, *account = plain.bank
    yield make_billzone(address=(plain.address[0], state))
    yield make_billzone(buyer=(state,))
    yield make_billzone(bank=(f"CARD - {state}", *account))
    yield make_billzone(bank=(state,))
    yield make_billzone(comment=(state,))


@pytest.mark.parametrize("state", ["CANCELLED", "Void", "Paid"])
@pytest.mark.parametrize("make", [vary_szamlazz, vary_nav, vary_billsoft, vary_alza, vary_billzone])
def test_state_is_never_silent(make: Make, state: str) -> None:
    for pdf in make(state):
        assert list_warnings(pdf) == [MESSAGE]


def test_sentence_about_the_state_warns() -> None:
    sentence = "This invoice has been cancelled"
    terms = (*alza.PLAIN.terms, sentence)
    for pdf in (make_szamlazz(comment=("One.", sentence)), make_alza(terms=terms)):
        assert list_warnings(pdf) == [MESSAGE]


def test_unit_can_be_a_state() -> None:
    numbers = szamlazz_hu.change_number(0, "2 void")
    lantern = szamlazz_hu.vary_row(numbers=numbers)
    jug, vase = nav_online.PLAIN.items
    cells = nav_online.change(jug.cells, {1: "void"})
    jugs = jug._replace(cells=cells)
    kettle = billsoft.with_cells(billsoft.PLAIN, {0: "3.00 void"})
    gnome = billzone.change_cell(1, "void")

    assert szamlazz_hu.list_warnings(lantern) == [MESSAGE]
    assert list_warnings(make_nav(items=(jugs, vase))) == [MESSAGE]
    assert billsoft.list_warnings(kettle) == [MESSAGE]
    assert billzone.list_warnings(gnome) == [MESSAGE]


def test_usual_text_is_no_state() -> None:
    method = alza.change_pair(alza.PLAIN.dates, "method", "Credit card")
    terms = (*alza.PLAIN.terms, "Keep the receipt in a dry place for two years.")

    assert not list_warnings(make_alza(dates=method))
    assert not list_warnings(make_alza(terms=terms))


@pytest.mark.parametrize(
    ("make", "languages"),
    [(make_billzone, billzone_labels.LANGUAGES), (make_szamlazz, szamlazz_labels.LANGUAGES)],
)
def test_word_of_a_file_is_never_silent(make: Callable[..., bytes], languages: Languages) -> None:
    role, first = IN_FILE
    for word in languages.list_words(role, first)[-2:]:
        assert list_warnings(make(comment=(word,))) == [MESSAGE]
