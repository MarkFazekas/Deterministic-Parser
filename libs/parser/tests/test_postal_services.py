"""Tests of Invoice / Postal Services: its fields, labels and pages, with known and with unknown wordings."""

import random
import re
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete
from made_postal_services import Drawn, MadeInvoice, make_invoice
from postal_services import (
    BOTH,
    FOREIGN,
    PLAIN,
    TOTAL_ROW,
    describe_missing,
    exchange,
    is_noticed,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
)

if TYPE_CHECKING:
    from made_postal_services import Order

# The labels that stand alone on their line, without those of the last row of a table.
ALONE = tuple(filter(re.compile("[a-z]_label$").search, PLAIN.texts))
# Values without which a document has a warning.
NEEDED = (
    *("number", "account", "swift", "iban", "tax_number", "issue", "due", "currency", "agreement"),
    *("site_code", "code", "buyer_tax_number", "second_number", "last_seller"),
)


@BOTH
def test_every_field(invoice: MadeInvoice) -> None:
    fields = read_fields(invoice)

    assert fields.pop("title") == invoice.texts["title"].text
    assert (fields.pop("kind", None) == "invoice") == (invoice is PLAIN)
    amounts = {"discount": "0", "surcharge": "0"}
    period = {"period_start": "2031-05-01", "period_end": "2031-05-31"}
    items = fields.pop("items")
    assert items[0] == amounts | {
        "article_number": "71001",
        "description": "Crate of kites",
        "unit": "PC",
        "quantity": "1250",
        "unit_price": "48360",
        "price_quantity": "1000",
        "vat_rate": "20",
        "net": "60450",
        "vat_base": "60450",
        "vat": "12091",
        "gross": "72541",
    }
    gross = [item["gross"] for item in items]
    assert gross == ["72541", "8341", "2810", "3854", "672"]
    assert fields == {
        "invoice_number": "KW-7719",
        "issue_date": "2031-06-03",
        "due_date": "2031-06-24",
        "currency": "HUF",
        "total": "88218",
        "seller_name": "Invented Couriers Ltd.",
        "seller_address": "MOCK HARBOUR\n71 Pretend Quay\n00071",
        "seller_account": "00000000-00000071",
        "seller_swift": "TESTED00",
        "seller_iban": "XX16 0000 0000 0071",
        "seller_tax_number": "00000071-0-00",
        "seller_group_tax_number": "00000072-0-00",
        "seller_eu_tax_number": "XX00000072",
        "supply_date": "2031-06-19",
        "payment_method": "Transfer",
        "order_number": "710533",
        "agreement_number": "880417",
        "identifier": "KWM",
        "contract_number": "990417",
        "mailing_name": "Kite Works Mock Ltd.",
        "mailing_address": "TRIAL KNOLL\nBox 17\n00418",
        "site_name": "Kite Works Mock Yard",
        "site_address": "TRIAL KNOLL\n19 Sample Dune\n00419",
        "buyer_name": "Kite Works Mock Ltd.",
        "buyer_address": "TRIAL KNOLL\n17 Sample Dune\n00417",
        "buyer_code": "417071",
        "buyer_tax_number": "00000417-0-00",
        "vat_rates": [
            amounts | {"rate": "5", "net": "640", "vat_base": "640", "vat": "32", "gross": "672"},
            amounts | {"rate": "20", "net": "72955", "vat_base": "72955", "vat": "14591", "gross": "87546"},
        ],
        "net_total": "73595",
        "discount_total": "0",
        "surcharge_total": "0",
        "vat_base_total": "73595",
        "vat_total": "14623",
        "gross_total": "88218",
        "offices": [
            period
            | {
                "agreement_number": "880417",
                "name": "Kite Harbour",
                "net": "67401",
                "gross": "80881",
                "reduced_net": "67401",
                "reduced_gross": "80882",
            },
            period
            | {
                "agreement_number": "880417",
                "name": "Mock Pier",
                "net": "6194",
                "gross": "7336",
                "reduced_net": "6194",
                "reduced_gross": "7336",
            },
        ],
        "office_details": [
            {
                "agreement_number": "880417",
                "name": "Mock Pier",
                "days": [{"day": "2031-05-06", "net": "2342"}, {"day": "2031-05-09", "net": "3852"}],
            },
            {
                "agreement_number": "880417",
                "name": "Kite Harbour",
                "days": [{"day": "2031-05-07", "net": "67401"}],
            },
        ],
        "office_details_total": "73595",
    }


def test_known_labels_cause_no_warning() -> None:
    answer = read_complete(PLAIN)

    assert not answer.warnings
    assert [text.name for text in answer.variable_texts] == ["footer", "payment_notes"]


def test_unknown_labels_come_back() -> None:
    warnings = read_complete(FOREIGN).warnings
    unknown = [warning.text for warning in warnings if warning.code == "unknown_label"]

    for name in ALONE:
        text = FOREIGN.texts[name].text
        assert any(printed and printed.startswith(text) for printed in unknown), text
    # A label that is printed again causes one warning.
    assert len(unknown) == len(set(unknown))
    assert [warning.code for warning in warnings].count("unknown_kind") == 1


@pytest.mark.parametrize("name", ALONE)
def test_unknown_label_in_known_document(name: str) -> None:
    text = FOREIGN.texts[name].text
    leftovers = list_leftovers(PLAIN.write(**{name: text}))

    assert text in "\n".join(leftovers)


@pytest.mark.parametrize("name", ["due_label", "net_label", "total_label", "offices_title", "days_label"])
def test_one_known_label_is_not_enough(name: str) -> None:
    """A result that is part known and part guessed would hide which of the two each value is."""
    # The word "Total" is no sign of a language.
    text = "INVOICE GRAND TOTAL" if name == "days_label" else PLAIN.texts[name].text

    assert list_leftovers(FOREIGN.write(**{name: text}))


@BOTH
@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("issue_label", "due_label"),
        ("supply_label", "due_label"),
        ("order_label", "contract_label"),
        ("tax_label", "group_label"),
        ("mailing_label", "buyer_label"),
        ("net_label", "gross_label"),
        ("discount_label", "surcharge_label"),
        ("total_net_label", "total_vat_label"),
        ("start_label", "office_net_label"),
    ],
)
def test_exchanged_labels(invoice: MadeInvoice, first: str, second: str) -> None:
    changed = exchange(invoice, first, second)

    # In an unknown language nothing tells that the labels are exchanged, but each of them comes back.
    if invoice is PLAIN:
        assert list_leftovers(changed)
    elif "gross" not in second:
        assert read_fields(changed)["total"] == "88218"


def test_same_unknown_wording_at_two_labels() -> None:
    assert "Written:" in list_leftovers(FOREIGN.write(due_label="Written:"))


@pytest.mark.parametrize("title", ["CREDIT NOTE", "PROFORMA", "CANCELLED"])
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
    assert answer.warnings == expected.warnings


@BOTH
@pytest.mark.parametrize("name", NEEDED)
def test_missing_value(invoice: MadeInvoice, name: str) -> None:
    assert is_noticed(invoice.write(**{name: ""}))


def test_missing_lines_close_up() -> None:
    """A line that a document does not have leaves no gap, so only the label tells what the next one is."""
    gone = {"swift": "", "group_label": "", "group_number": "", "identifier_label": "", "identifier": ""}
    changed = PLAIN.write(**gone)
    for name in ("iban", "tax_label", "tax_number", "contract_label", "contract"):
        changed = changed.move(name, down=-12)
    for below in ("eu_label", "eu_number"):
        changed = changed.move(below, down=-36)

    fields = read_fields(changed)
    assert fields.keys().isdisjoint(("seller_swift", "seller_group_tax_number", "identifier"))
    assert (fields["seller_eu_tax_number"], fields["contract_number"]) == ("XX00000072", "990417")
    assert "no SWIFT code, tax number of the group and identifier" in describe_missing(changed)


@BOTH
@pytest.mark.parametrize("name", ["seller", "mailing", "buyer"])
def test_long_name(invoice: MadeInvoice, name: str) -> None:
    text = "Mock Works of the Harbour and Pier"
    changed = invoice.write(**{name: text})
    if name == "seller":
        changed = changed.write(last_seller=text)

    assert read_fields(changed)[f"{name}_name"] == text


def test_closing_part_is_lost() -> None:
    gone = dict.fromkeys(("total_label", "total", "note", "second_note", "last_seller"), "")

    assert is_noticed(PLAIN.write(**gone))


@BOTH
def test_document_without_items(invoice: MadeInvoice) -> None:
    """Zeros agree with every order of the amounts, so they prove nothing in an unknown language."""
    label = "TOTAL" if invoice is PLAIN else TOTAL_ROW
    empty = replace(invoice, items=(), rates=(f"{label}|0|0|0|0|0|0",))
    empty = empty.write(total="0")

    if invoice is PLAIN:
        assert read_fields(empty)["total"] == "0"
    else:
        assert "EVERYTHING TOGETHER" in list_leftovers(empty)


def test_codes_of_a_complete_document() -> None:
    assert not list_warnings(PLAIN)
    assert not list_warnings(FOREIGN)
