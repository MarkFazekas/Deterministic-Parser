"""Tests of invoices of elopage whose labels are in another language, so that only their places tell what they are."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from elopage import PLAIN, list_leftovers, list_warnings, read_fields, vary
from made_elopage import DISCOUNT, ENGLISH, PAYMENT_LEFT, PAYMENT_RIGHT, MadeRow

if TYPE_CHECKING:
    from collections.abc import Mapping

    from made_elopage import Lines, MadeInvoice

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


CUSTOMER_LINES = ("Client: 4000031", "Client mail: kim@kites.example.com")


@pytest.mark.parametrize(
    "lines",
    [
        CUSTOMER_LINES,
        CUSTOMER_LINES[:1],
        CUSTOMER_LINES[1:],
    ],
)
def test_payment_page_confirms_the_customer(lines: Lines) -> None:
    fields = read_fields(replace(FOREIGN, customer=lines))

    assert fields["customer_id"] == "4000031"
    assert fields["customer_email"] == "kim@kites.example.com"


def test_two_customer_lines_confirm_each_other() -> None:
    fields = read_fields(replace(FOREIGN, customer=CUSTOMER_LINES, has_payment=False))

    assert fields["customer_id"] == "4000031"


@pytest.mark.parametrize("line", [*CUSTOMER_LINES, "Offer: 77"])
def test_unconfirmed_customer_line_is_a_leftover(line: str) -> None:
    foreign = replace(FOREIGN, customer=(line,), has_payment=False)

    assert list_leftovers(foreign) == [line]


def test_other_number_is_no_customer() -> None:
    assert list_leftovers(replace(FOREIGN, customer=("Offer: 77",))) == ["Offer: 77"]


def test_date_without_the_payment_method_is_a_leftover() -> None:
    left = (("Due:", ("05.02.2031",)),)

    assert list_leftovers(replace(FOREIGN, payment_left=left)) == ["Due:", "05.02.2031"]


def print_dates(invoice: MadeInvoice, day: str, updated: str) -> MadeInvoice:
    """Prints the date of the invoice on both pages, and that of the last change."""
    right = dict(PAYMENT_RIGHT) | {"Invoice Date:": day}
    texts = tuple(right.items())
    last_change = f"time updated {updated} 10:31"
    return replace(invoice, day=day, payment_right=texts, updated=last_change)


# spell-checker:disable -- the dates are in other languages
@pytest.mark.parametrize(
    ("day", "updated"),
    [
        ("4 de marzo de 2031", "miércoles, 5 de marzo de 2031,"),
        ("2031. gada 4. marts", "trešdiena, 2031. gada 5. marts,"),
        ("4 mars 2031", "mercredi 5 mars 2031"),
    ],
)
def test_dates_may_have_a_month_of_another_language(day: str, updated: str) -> None:
    fields = read_fields(print_dates(FOREIGN, day, updated))

    assert fields["issue_date"] == "2031-03-04"
    assert fields["payment_updated_on"] == "2031-03-05"
    assert fields["payment_updated_at"] == "10:31:00"


def test_payment_date_may_have_the_name_of_a_month() -> None:
    left = (("Paid on:", ("4 mars 2031",)), ("Payment method:", ("PayPal",)))

    assert read_fields(replace(FOREIGN, payment_left=left))["payment_received_on"] == "2031-03-04"


def test_last_change_decides_the_language() -> None:
    fields = read_fields(print_dates(FOREIGN, "4 mai 2031", "lundi 5 mai 2031,"))

    assert fields["issue_date"] == "2031-05-04"


def test_month_with_two_meanings_is_a_leftover() -> None:
    assert list_leftovers(print_dates(FOREIGN, "4 mai 2031", "February 05, 2031")) == ["4 mai 2031"]


def test_wrong_weekday_is_a_leftover() -> None:
    assert list_leftovers(print_dates(FOREIGN, "4 mars 2031", "lundi 5 mars 2031")) == ["lundi 5 mars 2031"]


def test_foreign_date_among_known_labels_is_a_leftover() -> None:
    assert list_leftovers(print_dates(PLAIN, "4 mars 2031", "February 05, 2031")) == ["4 mars 2031"]


# spell-checker:enable
