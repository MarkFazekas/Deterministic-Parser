"""Tests of Invoice / DHL Duty: its fields and labels, with known and with unknown wordings."""

import random
import re
from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from dhl_duty import (
    BOTH,
    FOREIGN,
    PLAIN,
    exchange,
    is_noticed,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
)
from made_dhl_duty import Drawn, MadeInvoice, make_invoice

if TYPE_CHECKING:
    from made_dhl_duty import Order

# What repeats another text of the page.
REPEATED = ("waybill_barcode", "number_barcode", "billing", "breakdown_vat", "own", "payable", "amount_barcode")
# The values without which a document has a warning.
NEEDED = (
    *("number", "waybill", "date", "due", "declaration", "supply", "page_number"),
    *("seller", "seller_tax_number", "website", "sender", "receiver"),
)
# The wordings of the labels that stand alone, by their names.
ALONE = tuple(filter(re.compile("label|header").search, PLAIN.texts))
# Their text goes on with a number.
WITH_NUMBER = frozenset(("duty_label", "import_label", "waybill_charge_label"))


@BOTH
def test_every_field(invoice: MadeInvoice) -> None:
    fields = read_fields(invoice)

    assert fields.pop("title") == invoice.texts["title"].text
    assert (fields.pop("kind", None) == "invoice") == (invoice is PLAIN)
    assert fields == {
        "invoice_number": "PPT0000719",
        "issue_date": "2031-02-09",
        "due_date": "2031-02-23",
        "currency": "HUF",
        "total": "17021.00",
        "seller_name": "Pretend Parcels Test Ltd.",
        "seller_tax_number": "00000071-0-00",
        "seller_address": "71 Invented Quay\n00071 Sample Port",
        "seller_website": "www.example.org",
        "buyer_name": "Mock Placeholder",
        "buyer_address": "17 Pretend Road\n00317 Mock Hill",
        "buyer_tax_number": "XX00000317",
        "partner_code": "SEASHELL",
        "waybill_number": "0071553",
        "sender_iata_code": "XCC",
        "consignee_iata_code": "XDD",
        "identification_number": "31XX0071TEST9",
        "supply_date": "2031-02-08",
        "consignee_name": "Mock Placeholder",
        "consignee_address": "17 Pretend Road\n00317 Mock Hill",
        "items": [
            {
                "name": "Duty paperwork",
                "quantity": "2",
                "unit_price": "915.00",
                "net": "1830.00",
                "vat_rate": "20.00",
                "vat": "366.00",
                "gross": "2196.00",
            },
            {
                "name": "Stamps",
                "quantity": "1",
                "unit_price": "600.00",
                "net": "600.00",
                "vat_rate": "0.00",
                "vat": "0.00",
                "gross": "600.00",
            },
        ],
        "net_total": "2430.00",
        "vat_total": "366.00",
        "gross_total": "2796.00",
        "vat_rates": [
            {"code": "S", "name": "Usual rate", "rate": "20.00", "base": "1830.00", "vat": "366.00"},
            {"code": "N", "name": "No tax", "rate": "0.00", "base": "600.00", "vat": "0.00"},
            {"code": "P", "name": "Customs", "rate": "0.00", "base": "14225.00", "vat": "0.00"},
        ],
        "duty": "3170.00",
        "import_vat": "11055.00",
        "waybill_charge": "0.00",
        "public_charges_total": "14225.00",
        "remarks": "Keep this page with the parcel.\nThe counter opens at nine o'clock.",
        "payment_method": "Cash",
    }


def test_known_labels_cause_no_warning() -> None:
    answer = read_complete(PLAIN)

    assert not answer.warnings
    assert [(text.name, text.text) for text in answer.variable_texts] == [
        ("closing_note", "Printed by a made-up program.")
    ]


def test_unknown_labels_come_back() -> None:
    warnings = read_complete(FOREIGN).warnings
    unknown = {warning.text for warning in warnings if warning.code == "unknown_label"}

    for name in WITH_NUMBER.symmetric_difference(ALONE):
        assert FOREIGN.texts[name].text in unknown
    assert {"Fiscal code:", "Border fee for border mark", "Left to settle:"} <= unknown
    # The labels that both tables have cause one warning.
    codes = [warning.code for warning in warnings]
    assert codes.count("unknown_label") == len(unknown)
    assert codes.count("unknown_kind") == 1


@pytest.mark.parametrize("name", ALONE)
def test_unknown_label_in_known_document(name: str) -> None:
    text = FOREIGN.texts[name].text

    if name in WITH_NUMBER:
        text = "Border fee"
    assert text in list_leftovers(PLAIN.write(**{name: text}))


@pytest.mark.parametrize("name", ["due_label", "duty_label", "item_header_3", "consignee_label", "own_label"])
def test_one_known_label_is_not_enough(name: str) -> None:
    """A result that is part known and part guessed would hide which of the two each value is."""
    known = {name: PLAIN.texts[name].text}

    assert list_leftovers(FOREIGN.write(**known))


@BOTH
@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("date_label", "due_label"),
        ("number_label", "waybill_label"),
        ("sender_label", "receiver_label"),
        ("duty_label", "import_label"),
        ("public_total_label", "own_label"),
        ("item_header_2", "item_header_3"),
        ("total_label", "breakdown_label"),
    ],
)
def test_exchanged_labels(invoice: MadeInvoice, first: str, second: str) -> None:
    changed = exchange(invoice, first, second)

    # In an unknown language nothing tells that the labels are exchanged, but each of them comes back.
    if invoice is PLAIN:
        assert list_leftovers(changed)
    else:
        assert read_fields(changed) == read_fields(invoice)


def test_same_unknown_wording_at_two_labels() -> None:
    assert "Written" in list_leftovers(FOREIGN.write(due_label="Written"))


@pytest.mark.parametrize("title", ["Credit note", "Proforma", "Cancelled"])
def test_other_title(title: str) -> None:
    assert title in list_leftovers(PLAIN.write(title=title))


def shuffle(drawn: list[Drawn]) -> list[Drawn]:
    return random.Random(7).sample(drawn, len(drawn))  # noqa: S311 -- it is no secret


@BOTH
@pytest.mark.parametrize("order", [shuffle, reversed])
def test_order_of_the_texts(invoice: MadeInvoice, order: Order) -> None:
    expected = read_complete(invoice)

    answer = parse_as(Complete, make_invoice(invoice, order), SHIPPED_LIBRARY)

    assert answer.data == expected.data


def test_optional_parts() -> None:
    gone = {"buyer_tax_number": "", "partner": "", "second_remark": "", "note": "", "payment": ""}
    fields = read_fields(PLAIN.write(**gone))

    assert fields["remarks"] == "Keep this page with the parcel."
    assert fields.keys().isdisjoint(("buyer_tax_number", "partner_code", "payment_method"))
    assert not list_warnings(PLAIN.write(**gone))


def test_address_of_three_lines() -> None:
    fields = read_fields(PLAIN.write(buyer_gap="Second yard", consignee_gap="Second yard"))

    assert fields["buyer_address"] == "17 Pretend Road\nSecond yard\n00317 Mock Hill"
    assert fields["consignee_address"] == fields["buyer_address"]


@BOTH
@pytest.mark.parametrize("name", NEEDED)
def test_missing_value(invoice: MadeInvoice, name: str) -> None:
    assert is_noticed(invoice.write(**{name: ""}))


@pytest.mark.parametrize("name", REPEATED)
def test_value_that_is_not_repeated(name: str) -> None:
    assert list_warnings(PLAIN.write(**{name: ""})) == ["part_missing"]


@pytest.mark.parametrize("name", ["seller_address", "seller_town"])
def test_half_of_an_address(name: str) -> None:
    assert list_leftovers(PLAIN.write(**{name: ""}))


def test_name_that_reaches_the_next_block() -> None:
    assert list_leftovers(PLAIN.write(buyer_name="Mock of the Pretend Harbour ".ljust(90, "n")))


def test_contents_stay_a_leftover() -> None:
    assert list_leftovers(PLAIN.write(contents="Books")) == ["Books"]


def test_second_page() -> None:
    first = PLAIN.write(page_number="Page 1 of 2")

    assert list_leftovers(first) == ["Page 1 of 2"]


def test_other_document_with_the_colons() -> None:
    colons = [name for name in PLAIN.texts if name.endswith("_colon")]
    others = dict.fromkeys(PLAIN.texts.keys() - colons, "")
    page = make_invoice(PLAIN.write(**others))

    assert parse_as(Incomplete, page, SHIPPED_LIBRARY).failure
