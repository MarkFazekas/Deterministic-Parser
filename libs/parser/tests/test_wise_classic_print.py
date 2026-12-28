"""Tests of made-up invoices like Invoice / Wise Classic as a browser prints them, with its own header and footer."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from wise_classic import PLAIN, list_leftovers, read_complete

if TYPE_CHECKING:
    from made_classic_invoices import ClassicInvoice

ADDRESS = "https://invoice.example/print"
PRINTED_ON = (24, 20, "12/27/2026, 10:15", 8)
TITLE = (240, 20, "Invoice A-17", 8)
PRINTED_FROM = (24, 830, ADDRESS, 8)
NUMBER = (560, 830, "{number}/{count}", 8)
CHAIR, CUSHION = PLAIN.items
TWO_PAGES = replace(PLAIN, items=(CHAIR, None, CUSHION))
BANNER = "Send money abroad with Wise."


@pytest.mark.parametrize("scale", [0.8, 1])
@pytest.mark.parametrize("banner", ["", BANNER], ids=["plain", "with banner"])
@pytest.mark.parametrize("invoice", [PLAIN, TWO_PAGES], ids=["one page", "two pages"])
def test_lines_in_the_margin_are_variable_text(invoice: ClassicInvoice, banner: str, scale: float) -> None:
    added = (PRINTED_ON, TITLE, PRINTED_FROM, NUMBER)
    printed = read_complete(replace(invoice, added=added, banner=banner, scale=scale))

    names = [part.name for part in printed.variable_texts]
    assert names == ["browser_header", "browser_footer"]
    assert printed.data == read_complete(PLAIN).data


def test_same_line_on_every_page_is_a_leftover() -> None:
    changed = replace(TWO_PAGES, added=((70, 830, "Pay soon", 10),))

    assert list_leftovers(changed) == ["Pay soon", "Pay soon"]


def test_overdue_notice_in_the_margin_is_a_leftover() -> None:
    notice = (24, 20, "Overdue 10:15 pay 500 USD now", 8)
    changed = replace(PLAIN, added=(notice, TITLE, PRINTED_FROM, NUMBER))

    assert list_leftovers(changed) == ["Overdue 10:15 pay 500 USD now", "Invoice A-17"]
