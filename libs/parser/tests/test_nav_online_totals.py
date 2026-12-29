"""Tests of the summary of Invoice / Nav Online, whose amounts have to agree."""

from typing import TYPE_CHECKING

import pytest
from nav_online import (
    BOTH,
    FOREIGN,
    PLAIN,
    TOTALS,
    change,
    list_leftovers,
    list_warnings,
    read_complete,
    vary,
    vary_foreign,
    vary_from,
    with_total,
)

if TYPE_CHECKING:
    from made_online_invoices import Lines, MadeInvoice

MARGIN = PLAIN.groups[1]


@pytest.mark.parametrize("name", TOTALS)
def test_one_unknown_label_leaves_its_total(name: str) -> None:
    _, amount = getattr(PLAIN, name)

    invoice = vary(**{name: ("Words", amount)})

    assert list_leftovers(invoice) == ["Words", amount]


@pytest.mark.parametrize("name", TOTALS)
def test_one_known_label_makes_the_others_leftovers(name: str) -> None:
    _, amount = getattr(FOREIGN, name)
    label, _ = getattr(PLAIN, name)
    invoice = vary_foreign(**{name: (label, amount)})

    assert "All in all:" in list_leftovers(invoice)


@pytest.mark.parametrize(
    ("name", "amount", "found"),
    [
        ("net", "4 580,01 HUF", "items add up to 4580.00, but the net total is 4580.01."),
        ("vat", "751,00 HUF", "rates adds up to 750.00, but the VAT total is 751.00."),
        ("gross", "5 331,00 HUF", "net total and the VAT add up to 5330.00, but the gross total is 5331.00."),
        ("payable", "5 000,00 HUF", "gross total is 5330.00, but the amount payable is 5000.00."),
    ],
)
def test_total_that_does_not_agree(name: str, amount: str, found: str) -> None:
    warnings = read_complete(with_total(PLAIN, name, amount)).warnings

    assert found in " ".join(warning.message for warning in warnings)
    assert amount in list_leftovers(with_total(FOREIGN, name, amount))


@pytest.mark.parametrize(
    "groups",
    [
        (("5%", "750,00 HUF"), MARGIN),
        (*PLAIN.groups, ("0%", "0,00 HUF")),
        (("20%", "375,00 HUF"), ("20%", "375,00 HUF"), MARGIN),
    ],
)
def test_groups_that_are_not_those_of_the_items(groups: tuple[Lines, ...]) -> None:
    assert "vat_rates_differ" in list_warnings(vary(groups=groups))
    assert "All in all:" in list_leftovers(vary_foreign(groups=groups))


@pytest.mark.parametrize(
    "groups",
    [
        (("20%", "750,00 HUF"), ("MGN", "0,00 HUF", "Margin scheme", "Margin scheme")),
        (("20%", "750,00 EUR"), MARGIN),
        (("20 %", "750,00 HUF"), MARGIN),
    ],
)
def test_unclear_groups_are_leftovers(groups: tuple[Lines, ...]) -> None:
    assert groups[0][1] in list_leftovers(vary(groups=groups))


def test_meaning_that_no_item_repeats_is_a_leftover() -> None:
    groups = change(PLAIN.groups, {1: ("MGN", "0,00 HUF", "Deposit")})

    assert list_leftovers(vary(groups=groups)) == ["Deposit"]


def test_unknown_heading_leaves_the_groups() -> None:
    assert "750,00 HUF" in list_leftovers(vary(heading="Words"))


@BOTH
def test_heading_without_groups_is_a_leftover(invoice: MadeInvoice) -> None:
    changed = vary_from(invoice, groups=(("", ""),))

    assert invoice.heading in list_leftovers(changed)
