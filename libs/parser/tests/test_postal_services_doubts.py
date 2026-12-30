"""Tests of doubtful documents of Invoice / Postal Services: a value is never lost and never read wrongly in silence."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from made_postal_services import RULE, Drawn
from postal_services import (
    BOTH,
    FOREIGN,
    PLAIN,
    change_item,
    describe_missing,
    exchange,
    is_noticed,
    list_leftovers,
    list_messages,
    list_warnings,
    reshape,
)

if TYPE_CHECKING:
    from made_postal_services import MadeInvoice

# Values with a form of their own. The account, for example, has digits and hyphens.
FORMED = (
    *("number", "account", "swift", "iban", "tax_number", "group_number", "eu_number", "issue", "supply", "due"),
    *("method", "currency", "order", "agreement", "identifier", "contract", "code", "buyer_tax_number", "total"),
)
RULE_LIKE = ("_____", "=====", f"17{RULE}", RULE[2:])
NAMES = ("seller", "mailing", "site", "buyer")
# Values that no ordinary word can be a part of.
NUMBERS = tuple(name for name in FORMED if name not in {"method", "identifier"})


@BOTH
@pytest.mark.parametrize("name", FORMED)
@pytest.mark.parametrize("form", ["{} Paid", "{} 88", "{} Fax: 23", "Paid"])
def test_text_behind_a_value(invoice: MadeInvoice, name: str, form: str) -> None:
    assert is_noticed(reshape(invoice, name, form))


@pytest.mark.parametrize("name", NUMBERS)
@pytest.mark.parametrize("form", ["{}PAID", "PAID{}"])
def test_letter_that_touches_a_value(name: str, form: str) -> None:
    assert is_noticed(reshape(PLAIN, name, form))


@pytest.mark.parametrize("text", ["2031.06.33", "03.06.2031", "2031-06-03", "2031.6.3"])
def test_other_date(text: str) -> None:
    assert text in list_leftovers(PLAIN.write(issue=text))


@BOTH
def test_exchanged_dates(invoice: MadeInvoice) -> None:
    assert is_noticed(exchange(invoice, "issue", "due"))


@BOTH
@pytest.mark.parametrize("name", ["seller", "seller_street", "mailing", "buyer_town", "note", "footer"])
@pytest.mark.parametrize("text", ["CANCELLED", "This invoice is void"])
def test_words_about_the_state(invoice: MadeInvoice, name: str, text: str) -> None:
    assert is_noticed(invoice.write(**{name: text}))


@BOTH
def test_cancelled_item(invoice: MadeInvoice) -> None:
    changed = change_item(invoice, 2, 0, 1, "Rope for the pier, cancelled")

    assert list_warnings(changed) == ["unknown_message"]


@BOTH
@pytest.mark.parametrize("name", NAMES)
def test_label_in_a_name(invoice: MadeInvoice, name: str) -> None:
    assert is_noticed(reshape(invoice, name, "{} Payment deadline: 17"))


@BOTH
@pytest.mark.parametrize("column", [0, 1])
def test_item_without_one_of_its_texts(invoice: MadeInvoice, column: int) -> None:
    changed = change_item(invoice, 2, 0, column, "")

    assert describe_missing(changed).startswith("An item has no ")


@BOTH
@pytest.mark.parametrize("text", ["", "7", "PC7"])
def test_other_unit(invoice: MadeInvoice, text: str) -> None:
    assert is_noticed(change_item(invoice, 2, 1, 0, text))


@BOTH
def test_word_for_an_article_number(invoice: MadeInvoice) -> None:
    assert list_warnings(change_item(invoice, 2, 0, 0, "Paid")) == ["unusual_number"]


def test_tariff_number() -> None:
    """No original has one, so nobody knows what it looks like."""
    number = Drawn(1, 503.7, 7.2, "4901", size=8)

    assert "4901" in list_leftovers(PLAIN.add(number))


@BOTH
@pytest.mark.parametrize("text", RULE_LIKE)
def test_something_else_for_the_line_below_the_header(invoice: MadeInvoice, text: str) -> None:
    assert text in list_leftovers(invoice.write(rule=text))


@BOTH
@pytest.mark.parametrize("right", [100, 300, 548])
def test_text_on_the_line_below_the_header(invoice: MadeInvoice, right: float) -> None:
    stamp = Drawn(1, 488, right, "Paid", size=8)

    assert is_noticed(invoice.add(stamp))


@BOTH
@pytest.mark.parametrize("text", ["7", "Paid"])
@pytest.mark.parametrize(
    ("page", "top", "across"),
    [
        (1, 123.4, 7.2),
        (1, 435.4, 7.2),
        (1, 375.4, 280.8),
        (1, 327.4, 290),
        (1, 496, 201.6),
        (1, 510, 201.6),
        (1, 503.7, 60),
        (1, 517.7, 40),
        (1, 660, 7.2),
        (1, 720, 300),
        (2, 99.4, 7.2),
        (2, 112, 300),
        (2, 198.4, 79.2),
        (2, 205.4, 554.4),
        (2, 420, 7.2),
        (2, 650, 440),
    ],
)
def test_stray_text(invoice: MadeInvoice, text: str, page: int, top: float, across: float) -> None:
    stray = Drawn(page, top, across, text, size=8)

    assert is_noticed(invoice.add(stray))


@pytest.mark.parametrize("text", ["640,00", "64O", "-640", "640.", "6.40", "0640"])
def test_amount_in_another_form(text: str) -> None:
    assert is_noticed(change_item(PLAIN, 4, 1, 3, text))


@pytest.mark.parametrize("quantity", ["1.000", "1,000"])
def test_quantity_of_a_free_item(quantity: str) -> None:
    """The amounts prove no quantity here."""
    first, second, *_, last = PLAIN.items
    others = ("71003|Rope for the pier|20%", "PC|2|2.777|5.554|0|0|5.554|1.110|6.664", "")
    free = ("71016|Greeting of the crew|5%", f"PC|{quantity}|0|0|0|0|0|0|0", "")
    changed = replace(PLAIN, items=(first, second, others, last, free))

    assert len(list_messages(changed, "ambiguous_number")) == 1


def test_foreign_discount() -> None:
    assert is_noticed(change_item(FOREIGN, 4, 1, 4, "7"))
