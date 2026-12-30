"""Tests of Invoice / billzone: the fields, optional parts and both boxes. The samples are in `cases`."""

from typing import Any

import pytest
from billzone import PLAIN, add_text, has_leftover, list_leftovers, read_complete, read_fields, vary
from made_billzone import FOOTER, SELLER, TABLE, TINY, USUAL

NUMBER, ISSUE, SUPPLY, DUE = PLAIN.details
TAX_NUMBER, VAT_ID, CODE = PLAIN.customer
WEBSITE, SELLER_NUMBER, SELLER_VAT_ID = PLAIN.codes
BOXES = (("details", "number"), ("customer", "code"))


def test_every_field_is_read() -> None:
    fields = read_fields(PLAIN)

    fields.pop("items")
    fields.pop("vat_rates")
    assert fields == {
        "title": "Invoice / e-Invoice",
        "kind": "invoice",
        "invoice_number": "GN-2031-07",
        "issue_date": "2031-02-04",
        "supply_date": "2031-02-03",
        "due_date": "2031-02-18",
        "seller_name": "Gnomes Test Ltd",
        "seller_address": "70007 Invented Town,\n7 Made-up Way",
        "seller_website": "gnomes.example.com",
        "seller_numbers": "70000007-7-77\nEX70000007",
        "payment_method": "CARD",
        "bank_name": "Made-up Bank",
        "bank_account": "70000007-70000070",
        "bank_iban": "EX77 7000 0070 7000 0070",
        "bank_swift_code": "GARDEN77",
        "buyer_name": "Kim Placeholder",
        "buyer_address": "90009 Test Village\n9 Example Road",
        "buyer_tax_number": "90000009-9-99",
        "buyer_vat_id": "EX90000009",
        "buyer_code": "G-909",
        "service_provider": "gnome-billing.example.com",
        "net_total": "3177",
        "vat_total": "570",
        "gross_total": "3747",
        "total": "3747",
        "currency": "HUF",
    }


@pytest.mark.parametrize(
    ("changes", "missing"),
    [
        ({"codes": (SELLER_NUMBER, SELLER_VAT_ID)}, {"seller_website"}),
        ({"codes": (WEBSITE,)}, {"seller_numbers"}),
        ({"codes": ()}, {"seller_website", "seller_numbers"}),
        ({"bank": ("CASH",)}, {"bank_name", "bank_account", "bank_iban", "bank_swift_code"}),
        (
            {"bank": ()},
            {"payment_method", "bank_name", "bank_account", "bank_iban", "bank_swift_code"},
        ),
        ({"provider": ""}, {"service_provider"}),
        ({"details": ()}, {"invoice_number", "issue_date", "supply_date", "due_date"}),
        ({"details": (NUMBER, ISSUE, DUE)}, {"supply_date"}),
        ({"details": (ISSUE, SUPPLY)}, {"invoice_number", "due_date"}),
        ({"customer": ()}, {"buyer_tax_number", "buyer_vat_id", "buyer_code"}),
        ({"customer": (TAX_NUMBER, CODE)}, {"buyer_vat_id"}),
        ({"customer": (VAT_ID,)}, {"buyer_tax_number", "buyer_code"}),
        (
            {"buyer": (), "buyer_address": (), "customer": ()},
            {"buyer_name", "buyer_address", "buyer_tax_number", "buyer_vat_id", "buyer_code"},
        ),
    ],
)
def test_optional_part_may_be_missing(changes: dict[str, Any], missing: set[str]) -> None:
    fields = read_fields(vary(**changes))

    assert read_fields(PLAIN).keys() - fields.keys() == missing


@pytest.mark.parametrize(("box", "name"), BOXES)
@pytest.mark.parametrize("printed", ["Paid", "GN 7", "GN-7 Paid", "GN-7 7", "2031-02-04", "Fax: 7", "#7"])
def test_number_with_another_form_is_a_leftover(box: str, name: str, printed: str) -> None:
    changes = {box: ((name, printed),)}

    assert printed in list_leftovers(vary(**changes))


@pytest.mark.parametrize("name", ["issue", "supply", "due"])
@pytest.mark.parametrize(
    "printed",
    [
        *("2031. Feb 30.", "2031. feb 04.", "2031. Fev 04.", "2031. Feb 4.", "2031. February 04.", "2031-02-04"),
        *("2031. Feb 04. 7", "2031. Feb 04. Paid", "04. Feb 2031.", "2031. 02 04.", "Paid"),
    ],
)
def test_date_with_another_form_is_a_leftover(name: str, printed: str) -> None:
    assert printed in list_leftovers(vary(details=(NUMBER, (name, printed))))


@pytest.mark.parametrize("name", ["tax_number", "vat_id"])
@pytest.mark.parametrize("printed", ["Paid", "7", "2031-02-04", "EX90000009 7", "EX90000009 Paid"])
def test_tax_number_with_another_form_is_a_leftover(name: str, printed: str) -> None:
    assert printed in list_leftovers(vary(customer=((name, printed),)))


def test_labels_in_another_order_are_leftovers() -> None:
    assert list_leftovers(vary(details=(ISSUE, NUMBER)))
    assert list_leftovers(vary(details=(NUMBER, DUE, SUPPLY)))
    assert list_leftovers(vary(details=(NUMBER, ISSUE, ISSUE)))
    assert list_leftovers(vary(customer=(CODE, VAT_ID)))
    assert list_leftovers(vary(customer=(NUMBER,)))


def test_labelled_line_in_an_address_is_a_warning() -> None:
    answer = read_complete(vary(buyer_address=("90009 Test Village", "Fax: 9")))

    assert "labelled_line_in_text" in [warning.code for warning in answer.warnings]


@pytest.mark.parametrize(
    "line",
    [
        "Payment due 7",
        "Customer",
        "9 Example Road, Partner code 7",
        "Issuer: 7",
        "Payment deadline 5",
        "Final amount payable 31-33",
        "9 Example Road, Payment deadline 5",
    ],
)
def test_label_in_an_address_is_a_leftover(line: str) -> None:
    assert line in list_leftovers(vary(buyer_address=("90009 Test Village", line)))


@pytest.mark.parametrize(
    ("left", "baseline", "size"),
    [
        (260, 62, USUAL),
        (170, 65.8, USUAL),
        (400, 65.8, USUAL),
        (450, 81.3, SELLER),
        (480, 103.9, TABLE),
        (540, 92, TABLE),
        (560, 92, USUAL),
        (480, 141.9, USUAL),
        (420, 178, USUAL),
        (25.5, 81.3, USUAL),
        (90, 100, USUAL),
        (450, 229, USUAL),
        (200, 232.4, USUAL),
        (300, 245.4, USUAL),
        (300, 261.4, USUAL),
        (22.5, 253, USUAL),
        (22.5, 326, USUAL),
        (322.5, 284.4, USUAL),
        (550, 284.4, USUAL),
        (450, 245.4, USUAL),
        (322.5, 310, USUAL),
        (200, 779.4, TABLE),
        (18.75, 789, TABLE),
        (18.75, 810, TINY),
        (290, 817, FOOTER),
        (450, 779.4, FOOTER),
        (60, 800.1, TINY),
        (290, 830, FOOTER),
        (290, 766, FOOTER),
    ],
)
@pytest.mark.parametrize("text", ["Paid", "7"])
def test_stray_text_is_a_leftover(left: float, baseline: float, size: float, text: str) -> None:
    assert has_leftover(add_text((left, baseline), text, size), text)


def test_long_name_of_the_customer_has_two_lines() -> None:
    name = ("Kim Placeholder of the Company for Garden Figures", "and Other Things")

    fields = read_fields(vary(buyer=name))

    assert fields["buyer_name"] == "\n".join(name)


@pytest.mark.parametrize("lines", [1, 3])
def test_address_can_have_another_number_of_lines(lines: int) -> None:
    address = ("9 Example Road",) * lines
    fields = read_fields(vary(buyer_address=address))

    assert fields["buyer_address"] == "\n".join(address)


def test_customer_without_an_address_is_a_leftover() -> None:
    assert "Kim Placeholder" in list_leftovers(vary(buyer_address=()))


def test_text_without_a_customer_is_a_leftover() -> None:
    assert list_leftovers(vary(words={"customer": ("Ship to", "Buyer")}))
