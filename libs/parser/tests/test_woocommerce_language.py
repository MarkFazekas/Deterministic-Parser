"""Tests of labels in other languages in Invoice / WooCommerce: when their place is enough, and when it is not."""

from typing import TYPE_CHECKING

import pytest
from woocommerce import (
    AMOUNT,
    MARCH,
    MIXED,
    PLAIN,
    drop_detail,
    is_complete,
    is_left,
    list_warnings,
    read_fields,
    vary,
    with_detail,
    with_values,
)

if TYPE_CHECKING:
    from made_shops import MadeShop

# spell-checker:disable -- the labels are in German
EURO = "\N{EURO SIGN}"
FOREIGN_DETAILS = (
    ("Rechnungsnummer:", ("MT70031",)),
    ("Rechnungsdatum:", (f"{MARCH} 3, 2031",)),
    *MIXED.details[2:],
)
FOREIGN = vary(MIXED, details=FOREIGN_DETAILS)
OTHER_TITLES = (
    "CREDIT NOTE",
    "QUOTATION",
    "RECEIPT",
    "PROFORMA",
    "Pro Forma Invoice",
    "PRO-FORMA",
    "Payment Reminder",
    "Order Confirmation",
)
FOREIGN_DATE = with_values(PLAIN, "MT70031", f"{MARCH} 3, 2031")
ONLY_TOTALS = vary(FOREIGN_DATE, totals=MIXED.totals)
OTHER_AMOUNT = f"1200.00 {EURO}"


def list_read_by_place(shop: MadeShop) -> list[str | None]:
    return [text for code, text in list_warnings(shop) if code == "unknown_label"]


def test_mixed_languages() -> None:
    fields = read_fields(MIXED)
    plain = read_fields(PLAIN)
    changed = {"issue_date": "2031-03-03", "order_date": "2031-03-02", "payment_method": "Nachnahme"}

    assert fields == plain | changed


def test_label_that_is_read_by_place_is_a_warning() -> None:
    labels = [label for label, _ in MIXED.details[2:]]
    totals = [label for label, _ in MIXED.totals]

    template = [MIXED.title, *labels, *MIXED.headers]

    assert list_read_by_place(MIXED) == template + totals


def test_only_the_totals_in_another_language() -> None:
    assert list_read_by_place(ONLY_TOTALS) == ["Zwischensumme", "Gesamtsumme"]


def test_unknown_title_needs_a_label_of_the_invoice() -> None:
    assert is_left(FOREIGN.title, FOREIGN)
    assert is_left("Rechnungsnummer:", FOREIGN)


@pytest.mark.parametrize("place", [0, 1])
def test_one_label_of_the_invoice_is_enough(place: int) -> None:
    changed = drop_detail(MIXED, place)

    assert MIXED.title in list_read_by_place(changed)


@pytest.mark.parametrize("title", OTHER_TITLES)
def test_english_title_of_another_document(title: str) -> None:
    assert is_left(title, vary(MIXED, title=title))
    assert is_left(title, vary(title=title))


@pytest.mark.parametrize("wording", ["Gesamtsumme", "GESAMTSUMME:"])
def test_totals_with_the_same_unknown_label(wording: str) -> None:
    changed = vary(MIXED, totals=(("Gesamtsumme", AMOUNT), (wording, AMOUNT)))

    assert is_left("Gesamtsumme", changed)


def test_months_alone_in_another_language() -> None:
    english = with_values(PLAIN, "MT70031", f"{MARCH} 3, 2031", "7031", f"{MARCH} 2, 2031")

    assert read_fields(english)["issue_date"] == "2031-03-03"
    assert not list_read_by_place(english)


@pytest.mark.parametrize(
    ("changed", "left"),
    [
        (vary(title="CREDIT NOTE"), "CREDIT NOTE"),
        (with_detail(1, "Due Date:", "May 3, 2031"), "Due Date:"),
        (with_detail(2, "Customer Number:", "7031"), "Customer Number:"),
        (vary(headers=("Product", "Quantity", "Net Price")), "Net Price"),
        (vary(totals=(("Deposit", AMOUNT), ("Total", AMOUNT))), "Deposit"),
        (vary(totals=(("Subtotal", AMOUNT), ("Estimate", AMOUNT))), "Estimate"),
        (vary(totals=(("Deposit", AMOUNT), ("Estimate", AMOUNT))), "Deposit"),
    ],
)
def test_unknown_label_in_an_english_document(changed: MadeShop, left: str) -> None:
    assert is_left(left, changed)


@pytest.mark.parametrize(
    ("changed", "left"),
    [
        (vary(MIXED, title="INVOICE"), "Produkt"),
        (vary(MIXED, title="CREDIT NOTE", headers=PLAIN.headers), "CREDIT NOTE"),
        (vary(MIXED, headers=("Produkt", "Quantity", "Zeilenpreis")), "Produkt"),
        (vary(MIXED, totals=(("Zwischensumme", AMOUNT), ("Total", AMOUNT))), "Zwischensumme"),
        (with_detail(2, "Order Number:", "7031", shop=MIXED), "Bestelldatum:"),
        (with_detail(0, "Kundennummer:", "7031", shop=MIXED), "Kundennummer:"),
        (with_detail(1, "Lieferdatum:", "May 3, 2031", shop=MIXED), "Lieferdatum:"),
        (with_detail(4, "Total", "Nachnahme", shop=MIXED), "Total"),
        (vary(ONLY_TOTALS, title="RECHNUNG"), "RECHNUNG"),
    ],
)
def test_known_label_beside_unknown_ones(changed: MadeShop, left: str) -> None:
    assert is_left(left, changed)


@pytest.mark.parametrize("place", [2, 3, 4])
def test_two_unknown_details_do_not_say_which_they_are(place: int) -> None:
    changed = drop_detail(MIXED, place)
    (first, _), (second, _) = changed.details[2:]

    assert is_left(first, changed)
    assert is_left(second, changed)


def test_unknown_labels_need_a_foreign_month() -> None:
    assert is_left("Bestellnummer:", with_values(MIXED, "MT70031", "May 3, 2031", "7031", "May 2, 2031"))


@pytest.mark.parametrize("subtotal", [AMOUNT, OTHER_AMOUNT])
def test_unknown_labels_need_amounts_that_add_up(subtotal: str) -> None:
    changed = vary(MIXED, totals=(("Zwischensumme", subtotal), ("Gesamtsumme", OTHER_AMOUNT)))

    assert is_left("Zwischensumme", changed)


@pytest.mark.parametrize("order", ["10234", "01324", "01243", "23401"])
def test_order_of_unknown_details_must_fit_the_values(order: str) -> None:
    details = [MIXED.details[int(place)] for place in order]

    assert not is_complete(vary(MIXED, details=tuple(details)))
