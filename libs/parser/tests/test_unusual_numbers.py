"""Tests of the warnings about numbers that something may touch, in the schemas that share the rules."""

from typing import TYPE_CHECKING, Any

import alza
import billsoft
import nav_online
import pytest
import szamlazz_hu
from made_alza import BANK, ORIGINAL
from made_szamlazz_hu import CODE_ROW, MadeRow

if TYPE_CHECKING:
    from made_online_invoices import MadeInvoice as MadeOnlineInvoice
    from made_szamlazz_hu import MadeInvoice

UNUSUAL = "unusual_number"
AMBIGUOUS = "ambiguous_number"
NAME, ADDRESS, _ = szamlazz_hu.PLAIN.seller
BANK_NAME = szamlazz_hu.PLAIN.bank[0]
METHOD, ORDER, SUPPLIED, ISSUED = szamlazz_hu.PLAIN.details


@pytest.mark.parametrize(
    "changes",
    [
        {"seller": (NAME, ADDRESS, "{tax_number} 300000317-3-31")},
        {"buyer": (NAME, ADDRESS, "{tax_number} 30000031-3-31, EX300000317")},
        {"contacts": ("{phone} +3100000003117",)},
        {"contacts": ("{phone} +3100000",)},
        {"number": ("{number} LAN-2031-31Paid",)},
        {"details": (METHOD, (ORDER[0], ("LA-7031x",)), SUPPLIED, ISSUED)},
        {"title": ("INVOICE LAN-2031-31x",)},
        # Its check digits are wrong.
        {"bank": (BANK_NAME, "{account} EX31 3000 0031 3107")},
    ],
)
def test_touched_number_of_szamlazz_warns(changes: dict[str, Any]) -> None:
    assert UNUSUAL in szamlazz_hu.list_warnings(szamlazz_hu.vary(**changes))


@pytest.mark.parametrize("number", ["31", "LAN31", "2031/31", "A-LAN-2031-31"])
def test_usual_number_has_no_warning(number: str) -> None:
    details = (METHOD, (ORDER[0], (number,)), SUPPLIED, ISSUED)

    assert not szamlazz_hu.list_warnings(szamlazz_hu.vary(details=details))


def test_touched_number_of_nav_warns() -> None:
    changed = nav_online.vary(numbers=("Number: ZQ-2031-6Paid",))

    assert nav_online.list_warnings(changed) == [UNUSUAL]


def test_touched_number_of_billsoft_warns() -> None:
    note = "Based on proforma P-CK/2031-000009x. This invoice needs no payment!"
    kettle = billsoft.KETTLE._replace(names=("Enamel kettle (Goods / service: 00.73.117)",))
    items = (kettle, billsoft.SPOUT)

    assert billsoft.list_warnings(billsoft.vary(closing=note)) == [UNUSUAL]
    assert billsoft.list_warnings(billsoft.vary(items=items)) == [UNUSUAL]


def test_touched_number_of_alza_warns() -> None:
    bic = alza.change_pair(BANK, "bic", "SAMPLE0")
    original = alza.change_pair(ORIGINAL, "original_number", "KTE-2032-31x")

    assert alza.list_warnings(alza.vary(number=" - KTE-2032-58x")) == [UNUSUAL]
    assert alza.list_warnings(alza.vary(details=bic)) == [UNUSUAL]
    assert UNUSUAL in alza.list_warnings(alza.vary(details=original))


def make_free(quantity: str) -> MadeInvoice:
    """Makes a document with an item that costs nothing."""
    numbers = (quantity, "0", "0", "20%", "0", "0")
    rates = (("{rate_line} 20 %:", "0"), ("Trellis relief:", "0"))
    rows = (MadeRow(numbers=numbers), CODE_ROW)
    sums = ("430", "0", "430")
    return szamlazz_hu.vary(rows=rows, sums=sums, rates=rates, total="430 Ft")


def make_free_online(quantity: str) -> MadeOnlineInvoice:
    """Makes the same with an online invoice."""
    zero = "0,00 HUF"
    jug, vase = nav_online.PLAIN.items
    cells = (quantity, "pcs", "0,00", "20%", "0,00", "0,00", "0,00")
    groups = (("20%", zero), ("MGN", zero, "Margin scheme"))
    jugs = jug._replace(cells=cells)
    changed = nav_online.vary(items=(jugs, vase), groups=groups)
    return nav_online.with_totals(changed, "830,00 HUF", zero, "830,00 HUF", "830,00 HUF")


def test_quantity_of_a_free_item_can_be_ambiguous() -> None:
    assert szamlazz_hu.list_warnings(make_free("1,000 pcs")) == [AMBIGUOUS]
    assert nav_online.list_warnings(make_free_online("3,000")) == [AMBIGUOUS]


@pytest.mark.parametrize("quantity", ["2,50", "3,00", "1 000,00"])
def test_other_quantity_of_a_free_item_is_clear(quantity: str) -> None:
    assert not szamlazz_hu.list_warnings(make_free(f"{quantity} pcs"))
    assert not nav_online.list_warnings(make_free_online(quantity))
