"""Tests of the schema Transaction statement / Card Payment with made-up statements; the samples are in `cases`."""

from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING

import pytest
from card_payment import (
    PLAIN,
    leave_out,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    read_incomplete,
    vary,
)
from checks import only
from deterministic_parser import SHIPPED_LIBRARY, UnknownLayout, parse_pdf
from made_statements import PAGE_BREAK, ExtraText, MadeStatement, make_statement

if TYPE_CHECKING:
    from collections.abc import Mapping

IBAN, BIC, ACCOUNT_NUMBER = PLAIN.account
_, CARD, CODE = PLAIN.details
LONG_WORD = "W" * 67
DATE_HEADER = (42.7, 45, "Value date", 8.25)
DESCRIPTION_HEADER = (155.1, 45, "Description", 8.25)
AMOUNT_HEADER = (520.4, 45, "Money out", 8.25)
FIELDS: Mapping[str, str] = MappingProxyType(
    {
        "issue_date": "2031-03-09",
        "iban": "QQ94TEST00000000000042",
        "account_number": "000000042",
        "currency": "EUR",
        "bank_name": "Brightwater Test",
        "account_holder": "Sam Placeholder",
        "account_holder_address": "7 Fictional Road\nSample City",
        "bic": "TEST0000",
        "value_date": "2031-03-05",
        "description": "Corner Shop",
        "paid_to": "CORNER SHOP, Sample City, GBR",
        "card_number": "400000******0010",
        "authorization_code": "Z9Y8X7",
        "money_out": "42.10",
        "money_out_currency": "EUR",
    }
)


def test_plain_statement() -> None:
    assert read_fields(PLAIN) == FIELDS
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize(
    ("changed", "missing"),
    [
        (vary(bank=()), {"bank_name"}),
        (vary(holder=()), {"account_holder"}),
        (vary(address=()), {"account_holder_address"}),
        (vary(bank=(), holder=(), address=()), {"bank_name", "account_holder", "account_holder_address"}),
        (vary(account=(BIC, ACCOUNT_NUMBER)), {"iban"}),
        (vary(account=(IBAN, ACCOUNT_NUMBER)), {"bic"}),
        (vary(account=()), {"iban", "bic", "account_number"}),
        (vary(account=(IBAN, ("BIC", ()), ACCOUNT_NUMBER)), {"bic"}),
        (vary(description=()), {"description"}),
        (vary(details=PLAIN.details[1:]), {"paid_to"}),
        (vary(details=PLAIN.details[::2]), {"card_number"}),
        (vary(description=(), details=(CARD, CODE)), {"description", "paid_to"}),
    ],
)
def test_what_is_missing_is_empty(changed: MadeStatement, missing: set[str]) -> None:
    assert read_fields(changed) == leave_out(FIELDS, missing)


@pytest.mark.parametrize(
    ("changed", "name", "expected"),
    [
        (vary(generated="Generated on March 9, 2031"), "issue_date", "2031-03-09"),
        (vary(title="Statement EUR"), "currency", "EUR"),
        (vary(amount="1,234,567.50 EUR"), "money_out", "1234567.50"),
        (vary(amount="1,234.00 JPY"), "money_out", "1234.00"),
        (vary(amount="1,234.567 KWD"), "money_out", "1234.567"),
        (vary(amount="-42.10 EUR"), "money_out", "-42.10"),
        (
            vary(bank=("Brightwater Test and", "Its Partners")),
            "bank_name",
            "Brightwater Test and\nIts Partners",
        ),
        (vary(holder=("Sam", "Placeholder")), "account_holder", "Sam\nPlaceholder"),
        (
            vary(address=("1 Road", "2 Road", PAGE_BREAK, "3 Road")),
            "account_holder_address",
            "1 Road\n2 Road\n3 Road",
        ),
        (
            vary(account=(("Account Number", ("0" * 29, "0" * 5)),)),
            "account_number",
            "00000000000000000000000000000\n00000",
        ),
        (vary(details=("Card: 4000 0000 0000 0010",)), "card_number", "4000 0000 0000 0010"),
        (vary(details=("To:", LONG_WORD)), "paid_to", LONG_WORD),
        (vary(details=("To: Shop", PAGE_BREAK, CODE)), "authorization_code", "Z9Y8X7"),
    ],
)
def test_data_is_returned_as_printed(changed: MadeStatement, name: str, expected: str) -> None:
    assert read_fields(changed)[name] == expected


@pytest.mark.parametrize(
    ("printed", "warnings"),
    [
        ("QQ94TEST00000000000042", []),
        ("QQ94 TEST 0000 0000 0000 42", []),
        ("QQ95TEST00000000000042", ["invalid_iban"]),
        ("TEST0000", ["invalid_iban"]),
    ],
)
def test_check_digits_of_the_iban(printed: str, warnings: list[str]) -> None:
    changed = vary(account=(("IBAN", (printed,)),))

    assert read_fields(changed)["iban"] == printed
    assert list_warnings(changed) == warnings


def test_amount_in_another_currency_than_the_statement() -> None:
    changed = vary(title="USD Statement")
    fields = read_fields(changed)

    assert (fields["currency"], fields["money_out_currency"]) == ("USD", "EUR")
    assert list_warnings(changed) == ["currencies_differ"]


@pytest.mark.parametrize(
    ("changed", "wording"),
    [
        (vary(title="EUR Summary"), "Summary"),
        (vary(generated="Printed on Mar 9, 2031"), "Printed on"),
        (vary(heading="Payment"), "Payment"),
        (vary(header=("Value date", "Details", "Money out")), "Details"),
    ],
)
def test_unknown_label_at_a_certain_place_is_a_warning(changed: MadeStatement, wording: str) -> None:
    warning = only(read_complete(changed).warnings)

    assert (warning.code, warning.text) == ("unknown_label", wording)
    assert read_fields(changed) == FIELDS


@pytest.mark.parametrize(
    ("changed", "leftovers"),
    [
        (vary(title="EUR Transaction"), ["EUR Transaction"]),
        (vary(heading="Description"), ["Description"]),
        (vary(header=("Value date", "Description", "Money in")), ["Money in", "42.10 EUR"]),
        (vary(header=("Booking date", "Description", "Money out")), ["Booking date", "Mar 5, 2031"]),
        (vary(title="EUR Statement 2"), ["EUR Statement 2"]),
        (vary(heading="Transaction 1"), ["Transaction 1"]),
        (vary(generated="Period Feb 1, 2031 - Mar 9, 2031"), ["Period Feb 1, 2031 - Mar 9, 2031"]),
        (vary(details=("To: SHOP Card: 400000******0010",)), ["To: SHOP Card: 400000******0010"]),
        (vary(account=(IBAN, ("Sort code", ("112233",)))), ["Sort code", "112233"]),
        (vary(account=(IBAN, IBAN)), ["IBAN", "QQ94TEST00000000000042"]),
        (vary(account=(IBAN, ("BIC", ("TEST0000", "closed")))), ["closed"]),
        (vary(details=("Card: Z9Y8X7", "Authorization code: 5")), ["Z9Y8X7"]),
        (vary(details=(CARD, "Fee: 5")), ["Fee: 5"]),
        (vary(details=(CARD, "Not refundable")), ["Not refundable"]),
        (vary(details=(f"To: {'W' * 63}", "Note: 5")), ["Note: 5"]),
        (
            vary(details=("Authorization code: 5", "To: Shop")),
            ["Authorization code: 5", "To: Shop"],
        ),
        (
            vary(details=(f"To: {'W' * 63}", "Card: 5000 5000", CARD)),
            [f"To: {'W' * 63}", "Card: 5000 5000", CARD],
        ),
    ],
)
def test_label_that_is_not_certain_is_a_leftover(changed: MadeStatement, leftovers: list[str]) -> None:
    assert list_leftovers(changed) == leftovers


def test_swapped_headers_are_leftovers() -> None:
    changed = vary(header=("Description", "Value date", "Money out"))
    answer = read_incomplete(changed)

    assert not answer.data.keys() & {"value_date", "description", "paid_to"}
    texts = [leftover.text for leftover in answer.leftovers]
    assert texts[:4] == ["Description", "Value date", PLAIN.day, "Corner Shop"]


@pytest.mark.parametrize(
    "printed",
    ["Feb 30, 2031", "Mar 0, 2031", "05/03/2031", "2031-03-05", "5 Mar 2031", "Abc 5, 2031", "Mar 5, 31"],
)
def test_unclear_date_is_a_leftover(printed: str) -> None:
    assert list_leftovers(vary(day=printed)) == [printed]
    generated = vary(generated=f"Generated on {printed}")
    assert printed in " ".join(list_leftovers(generated))


@pytest.mark.parametrize(
    "extra",
    [
        (20, 20, "12/27/2026, 10:15", 8),
        (39.7, 60, "Draft", 8.25),
        (39.7, 60, "Draft", 12.38),
        (250, 240, "Draft", 8.25),
        (353.1, 195, "Joint account", 8.25),
        (39.7, 215, "Overdraft 5", 8.25),
        (155.1, 330, "Other", 8.25),
        (155.1, 330, "To: Other", 4.5),
        (300, 802.5, "Draft", 8.25),
        (39.7, 815, "https://bank.example/print", 8),
    ],
)
def test_foreign_text_is_a_leftover(extra: ExtraText) -> None:
    assert extra[2] in list_leftovers(vary(extra=(extra,)))


@pytest.mark.parametrize("baseline", [176.2, 182], ids=["over each other", "half a line lower"])
def test_text_over_the_address_is_a_leftover(baseline: float) -> None:
    extra = (39.7, baseline, "Hidden", 8.25)

    assert "account_holder_address" not in read_incomplete(vary(extra=(extra,))).data


def test_other_text_beside_the_title_is_a_leftover() -> None:
    extra = (39.7, 98, "Slogan", 8.25)

    assert list_leftovers(vary(bank=(), extra=(extra,))) == ["Slogan"]


def test_address_far_below_the_name_is_a_leftover() -> None:
    extra = (39.7, 195, "Far away", 8.25)

    assert list_leftovers(vary(address=(), extra=(extra,))) == ["Far away"]


def test_second_transaction_is_a_leftover() -> None:
    second = ((42.7, 320, "Mar 6, 2031", 8.25), (519.9, 320, "5.00 EUR", 8.25))
    answer = read_incomplete(vary(extra=second))

    assert not answer.data.keys() & {"value_date", "money_out"}


def test_header_repeated_on_the_next_page() -> None:
    headers = (DATE_HEADER, DESCRIPTION_HEADER, AMOUNT_HEADER)
    details = (PLAIN.details[0], PAGE_BREAK, CARD, CODE)

    assert read_fields(vary(details=details, late_extra=headers)) == FIELDS


def test_address_goes_on_after_a_full_page() -> None:
    changed = vary(address=("7 Fictional Road", PAGE_BREAK, "Sample City"))

    assert read_fields(changed)["account_holder_address"] == "7 Fictional Road\nSample City"
    assert "Sample City" in list_leftovers(replace(changed, room=40))


def test_row_that_goes_on_after_a_page_with_room() -> None:
    headers = (DATE_HEADER, DESCRIPTION_HEADER, AMOUNT_HEADER)
    details = (PLAIN.details[0], PAGE_BREAK, CARD, CODE)
    changed = vary(details=details, late_extra=headers, room=30)

    assert list_leftovers(changed) == [CARD, CODE]


@pytest.mark.parametrize(
    ("changed", "failure"),
    [
        (vary(page_number="Page 1 of 3"), "SchemaError: The number of page 1 is missing"),
        (
            vary(header=("Value date", "", "Money out"), day=""),
            "SchemaError: The header of the table is missing",
        ),
    ],
    ids=["page number", "header"],
)
def test_missing_part(changed: MadeStatement, failure: str) -> None:
    assert read_incomplete(changed).failure == failure


@pytest.mark.parametrize("title", ["Statement", "EUR USD", "EURO Statement"])
def test_title_without_a_clear_currency(title: str) -> None:
    assert parse_pdf(make_statement(vary(title=title)), SHIPPED_LIBRARY) == UnknownLayout()


def test_title_without_a_date_is_another_layout() -> None:
    assert parse_pdf(make_statement(vary(generated="")), SHIPPED_LIBRARY) == UnknownLayout()
