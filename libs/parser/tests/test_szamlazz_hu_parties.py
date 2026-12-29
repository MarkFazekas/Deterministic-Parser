"""Tests of the seller, its bank and its contacts, and of the buyer of szamlazz-hu."""

from typing import TYPE_CHECKING

import pytest
from szamlazz_hu import PLAIN, list_leftovers, list_warnings, read_fields, vary

if TYPE_CHECKING:
    from made_szamlazz_hu import Lines


NAME, _, TAX = PLAIN.seller
BUYER, _, BUYER_TAX = PLAIN.buyer
BANK, ACCOUNT, ACCOUNT_NUMBER = PLAIN.bank
MAIL, PHONE = PLAIN.contacts


@pytest.mark.parametrize("line", ["Payment due: x", "Bank name: x", "a Bank name: x", "BUYER:", "Phone: 7"])
def test_label_in_an_address_is_a_leftover(line: str) -> None:
    with_seller = vary(seller=(NAME, line, TAX))
    with_buyer = vary(buyer=(BUYER, line, BUYER_TAX))

    assert line in list_leftovers(with_seller)
    assert line in list_leftovers(with_buyer)


def test_unknown_label_in_an_address_is_a_warning() -> None:
    line = "Member: 7"
    seller, buyer = (NAME, line, TAX), (BUYER, line, BUYER_TAX)
    changed = vary(seller=seller, buyer=buyer)

    assert list_warnings(changed) == ["labelled_line_in_text", "labelled_line_in_text"]


def test_tax_number_can_stand_in_the_address_too() -> None:
    line = "9 Made-up Road Tax number: 90000039-3-39"
    fields = read_fields(vary(buyer=(BUYER, line, BUYER_TAX)))

    assert fields["buyer"].endswith(line)
    assert fields["buyer_tax_number"] == "90000039-3-39"


@pytest.mark.parametrize("line", ["7", "Paid", "EX30000031"])
def test_text_below_a_tax_number_is_a_leftover(line: str) -> None:
    with_seller = vary(seller=(*PLAIN.seller, line))
    with_buyer = vary(buyer=(*PLAIN.buyer, line))

    assert line in list_leftovers(with_seller)
    assert line in list_leftovers(with_buyer)


@pytest.mark.parametrize("printed", ["30000031-3-31", "30000031-3-31, EX30000031", "EX 30000031", "3000003131"])
def test_tax_number_is_read(printed: str) -> None:
    changed = vary(seller=(NAME, f"{{tax_number}} {printed}"))

    assert read_fields(changed)["seller_tax_number"] == printed


@pytest.mark.parametrize("printed", ["30000031-3-31 Paid", "30000031-3-31 88", "30000031-3-317", "Paid", "2031.02.03."])
def test_tax_number_with_another_text_is_a_leftover(printed: str) -> None:
    changed = vary(seller=(NAME, f"{{tax_number}} {printed}"))

    assert f"Tax number: {printed}" in list_leftovers(changed)


def test_phone_can_stand_below_the_tax_number() -> None:
    changed = vary(seller=(*PLAIN.seller, PHONE), contacts=(MAIL,))

    assert read_fields(changed) == read_fields(PLAIN)


def test_second_phone_is_a_leftover() -> None:
    changed = vary(seller=(*PLAIN.seller, "{phone} +31000000099"))

    assert "+31000000099" in list_leftovers(changed)


def test_two_phones_in_a_line_leave_only_that_line() -> None:
    changed = vary(seller=(*PLAIN.seller, "{phone} +31000000031 or +31000000099"))

    assert list_leftovers(changed) == ["Phone: +31000000031 or +31000000099"]


@pytest.mark.parametrize("printed", ["+31000000031", "31 000 0031", "+31 (0) 7000-0031", "+31 1 000 0031"])
def test_phone_is_read(printed: str) -> None:
    changed = vary(contacts=(f"{{phone}} {printed}",))

    assert read_fields(changed)["seller_phone"] == printed


@pytest.mark.parametrize(
    "printed",
    ["+31000000031 Paid", "+31000000031 7", "2031.02.03.", "Paid", "30000031-3-31", "3 718"],
)
def test_phone_with_another_text_is_a_leftover(printed: str) -> None:
    changed = vary(contacts=(f"{{phone}} {printed}",))

    assert list_leftovers(changed) == [f"Phone: {printed}"]


def test_mailing_address_with_a_label_is_a_leftover() -> None:
    changed = vary(contacts=("{mail} 31 Way Payment due: 7", PHONE))

    assert "Mail to: 31 Way Payment due: 7" in list_leftovers(changed)


@pytest.mark.parametrize(
    "account",
    [
        ("{account}", ACCOUNT_NUMBER),
        ("{account} 30000031-31000003",),
        ("{account} 3000003131000003",),
        ("{account} EX31 3000 0031 3100",),
        ("{account} -",),
        ("{account} IBAN: EX49", ACCOUNT_NUMBER),
    ],
)
def test_account_is_read(account: Lines) -> None:
    changed = vary(bank=(BANK, *account))
    printed = "\n".join(account).removeprefix("{account}")

    assert read_fields(changed)["bank_account"] == printed.strip()


@pytest.mark.parametrize("stray", ["Paid", "7"])
def test_text_behind_an_account_is_a_leftover(stray: str) -> None:
    printed = f"{ACCOUNT_NUMBER} {stray}"

    assert printed in list_leftovers(vary(bank=(BANK, ACCOUNT, printed)))


@pytest.mark.parametrize("printed", ["Paid", "7", "2031.02.03."])
def test_other_text_is_no_account(printed: str) -> None:
    assert printed in list_leftovers(vary(bank=(BANK, ACCOUNT, printed)))


@pytest.mark.parametrize(
    "bank",
    [
        (*PLAIN.bank, "7"),
        ("{bank} 7", ACCOUNT, ACCOUNT_NUMBER),
        ("{bank} Made-up Bank {phone} 7", ACCOUNT, ACCOUNT_NUMBER),
        ("{account} Made-up Bank", "{bank}", ACCOUNT_NUMBER),
        ("Made-up Bank", ACCOUNT, ACCOUNT_NUMBER),
    ],
)
def test_other_text_in_the_bank_is_a_leftover(bank: Lines) -> None:
    assert list_leftovers(vary(bank=bank))


def test_codes_can_stand_behind_the_bank() -> None:
    changed = vary(bank=("{bank} Made-up Savings, SWIFT: ABCD", ACCOUNT, ACCOUNT_NUMBER))

    assert read_fields(changed)["bank_name"] == "Made-up Savings, SWIFT: ABCD"
