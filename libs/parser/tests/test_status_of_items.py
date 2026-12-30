"""Tests of the words about the state of a document in the names of items, in the schemas that share them."""

from typing import TYPE_CHECKING

import alza
import billsoft
import innvoice
import made_alza
import made_billzone
import made_dhl_duty
import made_innvoice
import made_netfone
import made_szamlazz_hu
import nav_online
import netfone
import pytest
from test_status_words import (
    MESSAGE,
    list_warnings,
    make_billsoft,
    make_billzone,
    make_nav,
    make_szamlazz,
)

if TYPE_CHECKING:
    from collections.abc import Callable


def name_szamlazz(*name: str) -> bytes:
    return make_szamlazz(rows=(made_szamlazz_hu.MadeRow(name=name), made_szamlazz_hu.CODE_ROW))


def name_nav(*name: str) -> bytes:
    jug, vase = nav_online.PLAIN.items
    return make_nav(items=(jug._replace(names=name), vase))


def name_billsoft(*name: str) -> bytes:
    kettle, spout = billsoft.PLAIN.items
    return make_billsoft(items=(kettle, spout._replace(names=name)))


def name_alza(*name: str) -> bytes:
    return made_alza.make_invoice(alza.vary_row(name=name))


def name_billzone(*name: str) -> bytes:
    return make_billzone(rows=(made_billzone.MadeRow(name=name), made_billzone.STAKE))


def name_innvoice(*name: str) -> bytes:
    return made_innvoice.make_invoice(innvoice.with_last_item(innvoice.PLAIN, names=name))


def name_dhl(name: str) -> bytes:
    paperwork, _ = made_dhl_duty.MadeInvoice().items
    named = f"{name}|1|600.00|600.00|0.00|0.00|600.00"
    return made_dhl_duty.make_invoice(made_dhl_duty.MadeInvoice(items=(paperwork, named)))


def name_netfone(name: str) -> bytes:
    return made_netfone.make_bill(netfone.change_name(netfone.PLAIN, 3, name))


NAMING = pytest.mark.parametrize(
    "make", [name_szamlazz, name_nav, name_billsoft, name_alza, name_billzone, name_innvoice, name_dhl, name_netfone]
)


@pytest.mark.parametrize("name", ["Old lantern CANCELLED", "Old lantern void", "CANCELLED", "Invalid."])
@NAMING
def test_name_of_an_item_has_a_clear_word(make: Callable[..., bytes], name: str) -> None:
    assert list_warnings(make(name)) == [MESSAGE]


@pytest.mark.parametrize("name", ["Lantern void", "CANCELLED"])
@pytest.mark.parametrize("make", [name_nav, name_billsoft, name_innvoice])
def test_each_line_of_a_name_is_checked_once(make: Callable[..., bytes], name: str) -> None:
    """The other layouts break a name only where its line is full."""
    assert list_warnings(make("Old lantern", name)) == [MESSAGE]


@pytest.mark.parametrize("name", ["Deposit", "Sample", "Paid parking", "Avoidance of voids"])
@NAMING
def test_usual_name_of_an_item_is_no_state(make: Callable[..., bytes], name: str) -> None:
    assert not list_warnings(make(name))
