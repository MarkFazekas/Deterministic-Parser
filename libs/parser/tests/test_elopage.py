"""Tests of Invoice / elopage: optional parts, pages, sums and labels. The samples are in `cases`."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from elopage import KITE, PLAIN, list_leftovers, list_warnings, read_complete, read_fields, vary, vary_row
from made_elopage import DISCOUNT, ENGLISH, PAGE_BREAK, PAYMENT_LEFT, PAYMENT_RIGHT, MadeRow

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_elopage import Lines

# Made-up wordings of a language that the schema does not know.
OTHER_LANGUAGE: Mapping[str, str] = MappingProxyType(
    {
        "shop": "Reseller of:",
        "number": "Slip:",
        "date": "Day:",
        "customer_id": "Client:",
        "customer_email": "Client mail:",
        "position": "Row",
        "description": "What",
        "quantity": "Count",
        "net_price": "Before tax",
        "rate": "Tax %",
        "gross_price": "After\ntax",
        "amount": "Whole",
        "total": "Sum",
        "small_rate": "Tax %",
        "net": "Before\ntax",
        "vat": "Tax",
        "vat_total": "Tax sum",
        "payment": "Paid",
    }
)


def use_dollars(printed: Lines) -> Lines:
    return tuple(text.replace("CHF", "$") for text in printed)


def test_every_field_is_read() -> None:
    line = "Cancellation invoice for invoice no. KITE-0007 dated 2. January 2031"
    fields = read_fields(vary(title="Cancellation invoice", cancelled=line))

    items = fields.pop("items")
    assert fields == {
        "title": "Cancellation invoice",
        "shop": "kite-shop",
        "seller": "Kites Test Ltd\n3 Invented Way",
        "seller_tax_number": "31",
        "seller_vat_ids": [{"vat_id": "XX31"}, {"vat_id": "YY31"}],
        "buyer": "Kim Placeholder\n9 Made-up Road",
        "buyer_vat_id": "ZZ31",
        "invoice_number": "KITE-0031",
        "issue_date": "2031-02-03",
        "cancelled_invoice_number": "KITE-0007",
        "cancelled_invoice_date": "2031-01-02",
        "customer_id": "4000031",
        "customer_email": "kim@kites.example.com",
        "currency": "CHF",
        "currency_symbol": "CHF",
        "total": "72.10",
        "net_total": "60.09",
        "vat_total": "12.01",
        "vat_rates": [{"rate": "20.00", "net": "60.09", "vat": "12.01"}],
        "payment_received_on": "2031-02-05",
        "transaction_id": "7000000031",
        "payment_method": "Credit card (**** 0031)",
        "payment_status": "Paid",
        "payment_updated_on": "2031-02-05",
        "payment_updated_at": "10:31:00",
    }
    assert [item["position"] for item in items] == [1]
    assert items[0]["details"] == "Workshop, performance period: 03.02.2031"
    assert items[0]["adjustments"][0]["gross_amount"] == "-2.46"


@pytest.mark.parametrize(
    ("changes", "missing"),
    [
        ({"shop": ()}, {"shop"}),
        ({"seller": ()}, {"seller", "seller_tax_number"}),
        ({"buyer": ()}, {"buyer", "buyer_vat_id"}),
        ({"customer": (), "has_payment": False}, {"customer_id", "customer_email"}),
        ({"has_payment": False}, {"payment_received_on", "payment_status"}),
        ({"notes": ()}, set[str]()),
        ({"footer": ()}, set[str]()),
    ],
)
def test_optional_part_may_be_missing(changes: dict[str, Any], missing: set[str]) -> None:
    every_field = read_fields(PLAIN).keys()

    assert missing <= every_field - read_fields(vary(**changes)).keys()


def test_customer_only_on_the_payment_page_is_read() -> None:
    assert read_fields(vary(customer=()))["customer_id"] == "4000031"


def test_row_continues_below_a_repeated_header() -> None:
    second = MadeRow(position="2")

    fields = read_fields(vary(rows=(KITE, PAGE_BREAK, second, DISCOUNT)))

    counts = [len(item["adjustments"]) for item in fields["items"]]
    assert counts == [0, 1]


@pytest.mark.parametrize("page_break", [PAGE_BREAK, "no header"])
def test_totals_may_be_alone_on_a_page(page_break: str) -> None:
    fields = read_fields(vary(rows=(*PLAIN.rows, page_break)))

    assert fields["total"] == "72.10"


@pytest.mark.parametrize("part", ["rates", "rate rows", "sums", "notes"])
def test_page_may_start_with_any_part_of_the_totals(part: str) -> None:
    answer = read_complete(vary(page_breaks=(part,)))

    assert answer.data == read_complete(PLAIN).data
    assert "vat_notes" in {text.name for text in answer.variable_texts}


def test_item_broken_over_pages_is_incomplete() -> None:
    assert "Discount (KITE)" in list_leftovers(vary(rows=(KITE, PAGE_BREAK, DISCOUNT)))


def test_rows_without_a_header_are_leftovers() -> None:
    second = MadeRow(position="2")

    assert "Kite building" in list_leftovers(vary(rows=(KITE, "no header", second)))


@pytest.mark.parametrize("printed", ["Page 1 / 2", "Page {page} / 3", "{page} / {count} x"])
def test_wrong_page_number_is_a_leftover(printed: str) -> None:
    leftovers = list_leftovers(vary(page_number=printed))

    assert printed.format(page=2, count=2) in leftovers


def test_other_notice_on_a_later_page_is_returned() -> None:
    extra = ((63.6, 707.5, "Another notice.", 7.2), (63.6, 715.8, "It goes on.", 7.2))

    texts = [text.text for text in read_complete(vary(late_extra=extra)).variable_texts]

    assert "Another notice.\nIt goes on.\nPlease pay this sample.\nClick here or not." in texts


def test_header_and_footer_of_a_browser_are_no_data() -> None:
    added = (
        (24, 14, "2/3/2031, 10:31 AM", 8),
        (280, 14, "Kites", 8),
        (24, 822, "https://kites.example.com/invoice", 8),
    )
    first = (*added, (560, 822, "1/2", 8))
    last = (*added, (560, 822, "2/2", 8))
    answer = read_complete(vary(extra=first, late_extra=last))

    names = [text.name for text in answer.variable_texts]
    assert names[:2] == ["browser_header", "browser_footer"]


def test_sums_that_do_not_agree_are_a_warning() -> None:
    row = vary_row(numbers=("2", "31,07 CHF", "20,00 %", "37,30 CHF", "75,00 CHF"))
    rates = (("20,00 %", "50,00 CHF", "11,00 CHF"),)
    wrong = vary(rows=row.rows, rates=rates, sums=("60,00 CHF", "12,01 CHF"))

    assert not list_warnings(PLAIN)
    warnings = list_warnings(wrong)
    assert len(warnings) == 7
    assert set(warnings) == {"amounts_do_not_add_up"}


def test_several_vat_rates_are_read() -> None:
    rates = (("20,00 %", "50,00 CHF", "10,00 CHF"), ("20,00 %", "10,09 CHF", "2,01 CHF"))

    fields = read_fields(vary(rates=rates))
    assert [rate["net"] for rate in fields["vat_rates"]] == ["50.00", "10.09"]


def test_shared_currency_sign_gives_no_currency() -> None:
    item = MadeRow(numbers=use_dollars(KITE.numbers))
    discount = MadeRow(position="", numbers=use_dollars(DISCOUNT.numbers))
    dollars = vary(
        rows=(item, discount),
        total="72,10 $",
        rates=(use_dollars(PLAIN.rates[0]),),
        sums=use_dollars(PLAIN.sums),
        has_payment=False,
    )

    assert "currency" not in read_fields(dollars)
    assert list_warnings(dollars) == ["ambiguous_currency"]


@pytest.mark.parametrize("name", sorted(OTHER_LANGUAGE))
def test_one_unknown_label_means_something_else(name: str) -> None:
    text = OTHER_LANGUAGE[name].partition("\n")[0]

    leftovers = list_leftovers(vary(words={name: OTHER_LANGUAGE[name]}))

    assert any(text in leftover for leftover in leftovers)


# An invoice whose labels are all unknown, except for some on the payment page.
FOREIGN = vary(
    words=OTHER_LANGUAGE,
    title="Bill",
    seller=("Kites Test Ltd", "Tax XX31"),
    buyer=("Kim",),
)


def test_other_language_is_known_by_its_places() -> None:
    payment = {"Received payment:": "Paid on:", "Transaction ID:": "Paid with:", "Invoice Date:": "Day:"}
    foreign = replace(FOREIGN, words={**OTHER_LANGUAGE, **payment})
    expected = read_fields(vary(seller=("Kites Test Ltd",), buyer=("Kim",)))
    # Nobody knows that this is a tax number.
    expected.update(title="Bill", seller="Kites Test Ltd\nTax XX31")

    assert read_fields(foreign) == expected
    warnings = list_warnings(foreign)
    assert warnings.count("unknown_tax_labels") == 2
    assert warnings.count("unknown_label") == len(warnings) - 2


@pytest.mark.parametrize(
    "changes",
    [
        {"title": "Invoice"},
        {"seller": ("Kites Test Ltd", "VAT ID XX31")},
        {"buyer": ("Kim", "VAT ID: ZZ31")},
        {"words": {**OTHER_LANGUAGE, "shop": ENGLISH["shop"]}},
        {"words": {**OTHER_LANGUAGE, "customer_id": "Customer ID:"}},
        {"words": {**OTHER_LANGUAGE, "date": "Invoice Date:"}},
        {"words": {**OTHER_LANGUAGE, "quantity": "Qty"}},
        {"words": {**OTHER_LANGUAGE, "quantity": "Total"}},
        {"words": {**OTHER_LANGUAGE, "vat": "VAT"}},
    ],
)
def test_one_known_label_means_a_known_language(changes: dict[str, Any]) -> None:
    leftovers = list_leftovers(replace(FOREIGN, **changes))

    assert "Slip: KITE-0031" in leftovers
    assert "Sum" in leftovers


def test_payment_page_corrects_the_first_page() -> None:
    other_day = tuple(
        ("Invoice Date:", "9. February 2031") if row[0] == "Invoice Date:" else row for row in PAYMENT_RIGHT
    )

    assert list_leftovers(replace(FOREIGN, payment_right=other_day)) == ["9. February 2031"]


@pytest.mark.parametrize(
    "changes",
    [
        {"total": "72,11 CHF"},
        {"rows": (MadeRow(numbers=("2", "37,28 CHF", "20,00 %", "31,07 CHF", "74,56 CHF")), DISCOUNT)},
        {"payment_left": (*PAYMENT_LEFT, ("Extra:", ("7",)))},
        {"payment_left": (("Extra:", ("7",)), *PAYMENT_LEFT)},
        {"payment_right": (*PAYMENT_RIGHT, ("Extra:", "7"))},
        {"payment_right": (*PAYMENT_RIGHT, ("Extra:", ""))},
        {"customer": ("Client: A-31",)},
        {"customer": ("Client 4000031",)},
    ],
)
def test_doubt_in_another_language_makes_leftovers(changes: dict[str, Any]) -> None:
    assert list_leftovers(replace(FOREIGN, **changes))
