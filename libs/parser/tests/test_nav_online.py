"""Tests of Invoice / Nav Online: its parts, present and absent, with known and with unknown labels."""

from typing import TYPE_CHECKING

import pytest
from checks import only
from nav_online import (
    BOTH,
    FOREIGN,
    PLAIN,
    change,
    drop,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
    vary_foreign,
    vary_from,
    with_totals,
)

if TYPE_CHECKING:
    from made_online_invoices import MadeInvoice

PERIOD = "Supplied in period: 2031.04.01.-2031.04.30."
OTHER_PERIOD = "Between: 2031.04.01.-2031.04.30."
NOTE = "Settlement/payment by the period"
OTHER_NOTE = "Settled by the month"
NOTHING = "0,00 HUF"


def fill(invoice: MadeInvoice, period: str, note: str, vat_label: str) -> MadeInvoice:
    """Adds the optional parts. The bank account then stands below its label."""
    tax_number, registration, bank_account = invoice.seller_rows
    rows = (tax_number, registration, bank_account.replace(": ", ":\n"))
    changed = vary_from(invoice, seller_rows=rows, period=period, note=note)
    return vary_from(changed, vat_number=(vat_label, "EX00000081"))


def empty(invoice: MadeInvoice) -> MadeInvoice:
    """Takes the items away, and with them all amounts."""
    changed = vary_from(invoice, items=(), groups=())
    return with_totals(changed, NOTHING, NOTHING, NOTHING, NOTHING)


def test_every_field() -> None:
    assert read_fields(fill(PLAIN, PERIOD, NOTE, "Community VAT no.:")) == {
        "invoice_number": "ZQ-2031-6",
        "issue_date": "2031-05-08",
        "due_date": "2031-05-21",
        "currency": "HUF",
        "total": "5330.00",
        "title": "INVOICE",
        "kind": "invoice",
        "seller": "Maple Test Pottery\nSampleland 00008 Nowhere, 8 Invented Lane",
        "seller_tax_number": "00000081-0-00",
        "seller_registration_number": "00008173",
        "seller_vat_number": "EX00000081",
        "bank_account": "00000000-00000081-00000000",
        "seller_note": "Workers' cooperative",
        "buyer": "Sam Placeholder\n31 Pretend Road\nSample City",
        "buyer_tax_number": "00000313-0-00",
        "payment_method": "card",
        "supply_date": "2031-05-06",
        "supply_start": "2031-04-01",
        "supply_end": "2031-04-30",
        "period_note": "Settlement/payment by the period",
        "items": [
            {
                "vat_rate": "20",
                "name": "Clay jug",
                "note": "Blue glaze",
                "quantity": "3.00",
                "unit": "pcs",
                "unit_price": "1250.00",
                "vat": "750.00",
                "net": "3750.00",
                "gross": "4500.00",
            },
            {
                "vat_code": "MGN",
                "name": "Old vase",
                "note": "Margin scheme, Chipped",
                "quantity": "1.00",
                "unit": "pcs",
                "unit_price": "830.00",
                "vat": "0.00",
                "net": "830.00",
                "gross": "830.00",
            },
        ],
        "net_total": "4580.00",
        "vat_rates": [
            {"rate": "20", "vat": "750.00"},
            {"code": "MGN", "name": "Margin scheme", "vat": "0.00"},
        ],
        "vat_total": "750.00",
        "gross_total": "5330.00",
    }


def test_unknown_labels_change_only_the_title() -> None:
    invoice = fill(FOREIGN, OTHER_PERIOD, OTHER_NOTE, "Union code:")
    expected = read_fields(fill(PLAIN, PERIOD, NOTE, "Community VAT no.:"))
    expected.pop("kind")

    assert read_fields(invoice) == expected | {
        "title": "BILL",
        "seller_note": "Potters' guild",
        "period_note": OTHER_NOTE,
    }
    assert set(list_warnings(invoice)) == {"unknown_label", "unknown_kind", "unknown_message", "dates_by_order"}


def test_known_labels_have_no_warnings() -> None:
    assert not list_warnings(PLAIN)


def test_program_is_a_variable_text() -> None:
    program = only(read_complete(PLAIN).variable_texts)

    assert (program.name, program.text) == ("program", "Sample Program")


@BOTH
@pytest.mark.parametrize(
    ("place", "name"),
    [(0, "seller_tax_number"), (1, "seller_registration_number"), (2, "bank_account")],
)
def test_absent_row_of_the_seller(invoice: MadeInvoice, place: int, name: str) -> None:
    changed = vary_from(invoice, seller_rows=drop(invoice.seller_rows, place))
    expected = read_fields(invoice)
    expected.pop(name)

    assert read_fields(changed) == expected


@BOTH
def test_earlier_design_has_two_numbers_side_by_side(invoice: MadeInvoice) -> None:
    tax_number, registration, bank_account = invoice.seller_rows
    earlier = vary_from(invoice, seller_rows=(tax_number, bank_account), beside=registration)

    assert read_fields(earlier) == read_fields(invoice)


@pytest.mark.parametrize(
    ("invoice", "seller", "buyer"),
    [(PLAIN, "Seller:", "Buyer:"), (FOREIGN, "Vendor:", "Client:")],
)
def test_parties_without_anything(invoice: MadeInvoice, seller: str, buyer: str) -> None:
    labels = vary_from(invoice, seller=(seller,), buyer=(buyer,))
    changed = vary_from(labels, seller_rows=(), buyer_rows=(), status="")
    names = " ".join(read_fields(changed))

    assert "seller" not in names
    assert "buyer" not in names


@BOTH
@pytest.mark.parametrize("name", ["status", "program", "terms", "numbers"])
def test_absent_parts(invoice: MadeInvoice, name: str) -> None:
    fields = read_fields(vary_from(invoice, **{name: ()}))

    assert fields["items"] == read_fields(invoice)["items"]


@pytest.mark.parametrize(
    ("place", "name"),
    [(0, "payment_method"), (1, "supply_date"), (2, "issue_date"), (3, "due_date")],
)
def test_absent_term(place: int, name: str) -> None:
    expected = read_fields(PLAIN)
    expected.pop(name)

    assert read_fields(vary(terms=drop(PLAIN.terms, place))) == expected


@pytest.mark.parametrize("place", range(4))
def test_absent_term_with_unknown_labels(place: int) -> None:
    """Without one of them, nobody can tell which date is which."""
    terms = drop(FOREIGN.terms, place)

    assert list_leftovers(vary_foreign(terms=terms)) == list(terms)


def test_document_without_items() -> None:
    assert read_fields(empty(PLAIN))["total"] == "0.00"
    # With unknown labels, no amount proves what the others are.
    assert NOTHING in list_leftovers(empty(FOREIGN))


def test_period_without_note() -> None:
    fields = read_fields(vary(period=PERIOD))

    assert fields["supply_start"] == "2031-04-01"
    assert fields["supply_end"] == "2031-04-30"
    assert list_leftovers(vary_foreign(period=OTHER_PERIOD)) == [OTHER_PERIOD]


@pytest.mark.parametrize("note", ["Cash accounting", f"{NOTE} 5"])
def test_other_note_is_a_leftover(note: str) -> None:
    assert list_leftovers(vary(period=PERIOD, note=note)) == [note]


@BOTH
def test_note_without_period_is_a_leftover(invoice: MadeInvoice) -> None:
    assert list_leftovers(vary_from(invoice, note=NOTE))


@BOTH
@pytest.mark.parametrize("printed", ["2031.04.30.-2031.04.01.", "2031.04.01.", "2031.04.01.-2031.04.31.", "April"])
def test_unclear_period_is_a_leftover(invoice: MadeInvoice, printed: str) -> None:
    label = "Supplied in period" if invoice is PLAIN else "Between"
    period = f"{label}: {printed}"

    assert period in list_leftovers(vary_from(invoice, period=period, note=NOTE))


def test_table_without_a_label_is_a_leftover() -> None:
    header = change(PLAIN.header, {4: ("",)})

    assert "Clay jug" in list_leftovers(vary(header=header))
