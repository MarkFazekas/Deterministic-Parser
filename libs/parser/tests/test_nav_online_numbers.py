"""Tests of the numbers of the seller of Invoice / Nav Online, and of the note below them."""

from typing import TYPE_CHECKING

import pytest
from nav_online import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    join_leftovers,
    list_leftovers,
    list_warnings,
    read_fields,
    vary,
    vary_foreign,
    vary_from,
)

if TYPE_CHECKING:
    from made_online_invoices import MadeInvoice


@pytest.mark.parametrize("row", ["Paid", "Phone: 555", "Due date: 2031.05.06.", "Local tax number: 00000081-0-00"])
def test_other_row_of_the_seller_is_a_leftover(row: str) -> None:
    assert row in list_leftovers(vary(seller_rows=(*PLAIN.seller_rows, row)))
    assert row in list_leftovers(vary(seller_rows=(row, *PLAIN.seller_rows)))


@pytest.mark.parametrize("row", ["Phone: 555", "Fax: 00008174", "Union code: EX00000081"])
def test_other_number_with_unknown_labels(row: str) -> None:
    assert row in list_leftovers(vary_foreign(seller_rows=(*FOREIGN.seller_rows, row)))


def test_label_with_the_number_of_another_one() -> None:
    rows = ("Registration number: 00000081-0-00", "Local tax number: 00008173")

    assert list_leftovers(vary(seller_rows=rows)) == list(rows)


def test_one_unknown_label_for_two_numbers() -> None:
    rows = ("Fiscal code: 00000081-0-00", "Fiscal code: 00008173")

    assert rows[1] in list_leftovers(vary_foreign(seller_rows=rows))


@pytest.mark.parametrize(
    "rows",
    [("Local tax number:\nEX 81",), ("Local tax number:", "Paid"), ("Local tax number: 81 73",)],
)
def test_unclear_number_below_or_behind_a_label(rows: tuple[str, ...]) -> None:
    assert "Local tax number:" in join_leftovers(vary(seller_rows=rows))


@pytest.mark.parametrize("beside", ["Paid", "Phone: 555", "Registration number:"])
def test_other_text_beside_the_tax_number(beside: str) -> None:
    assert beside in join_leftovers(vary(beside=beside))


def test_other_text_beside_the_vat_number() -> None:
    rows = ("Local tax number: 00000081-0-00", "Paid", "Bank account no.:\n00000000-00000081-00000000")

    assert "Paid" in join_leftovers(vary(seller_rows=rows, vat_number=("Community VAT no.:", "EX00000081")))


@pytest.mark.parametrize(
    ("invoice", "label"),
    [(PLAIN, "Community VAT no.:"), (FOREIGN, "Union code:")],
)
def test_vat_number_without_a_registration_number(invoice: MadeInvoice, label: str) -> None:
    tax_number, _, bank_account = invoice.seller_rows
    rows = (tax_number, "", bank_account.replace(": ", ":\n"))
    fields = read_fields(vary_from(invoice, seller_rows=rows, vat_number=(label, "EX00000081")))

    assert fields["seller_vat_number"] == "EX00000081"
    assert fields["bank_account"] == "00000000-00000081-00000000"
    assert "seller_registration_number" not in fields


@pytest.mark.parametrize(
    ("place", "printed"),
    [(0, "00000081-0-007"), (1, "000081735"), (2, "00000000-000000817")],
)
def test_number_with_another_form_gives_a_warning(place: int, printed: str) -> None:
    label = PLAIN.seller_rows[place].split(":")[0]
    rows = change(PLAIN.seller_rows, {place: f"{label}: {printed}"})

    assert printed in read_fields(vary(seller_rows=rows)).values()
    assert list_warnings(vary(seller_rows=rows)) == ["unusual_number"]


@BOTH
def test_unknown_note_about_the_seller(invoice: MadeInvoice) -> None:
    """It could say that the document is cancelled."""
    changed = vary_from(invoice, status="Cancelled")

    assert read_fields(changed)["seller_note"] == "Cancelled"
    assert "unknown_message" in list_warnings(changed)
