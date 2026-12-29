"""Tests of the two wordings of each label of billzone, and of the title."""

import re

import pytest
from billzone import (
    FOREIGN_WORDS,
    GNOME,
    PLAIN,
    has_leftover,
    list_leftovers,
    list_warnings,
    read_complete,
    read_fields,
    vary,
)
from deterministic_parser.schemas.invoice.billzone.v0001.labels import PAIRS
from made_billzone import FOREIGN, PAGE_BREAK, STAKE, TABLE, WORDS, MadeInvoice, Words

UNKNOWN = "unknown_second_wordings"
IN_FOREIGN = vary(words=FOREIGN_WORDS)
NAMES = tuple(WORDS)


def replace_second(name: str, second: str, words: Words) -> MadeInvoice:
    """Changes the second wording of one label."""
    first, _ = WORDS[name]
    return vary(words={**words, name: (first, second)})


def replace_first(name: str, first: str) -> MadeInvoice:
    """Changes the English wording of one label."""
    _, second = WORDS[name]
    return vary(words={name: (first, second)})


def test_other_language_gives_one_warning() -> None:
    answer = read_complete(IN_FOREIGN)
    warnings = [warning for warning in answer.warnings if warning.code == UNKNOWN]
    texts = {text.name: text.text for text in answer.variable_texts}

    assert len(warnings) == 1
    quoted = {f'"{second}"' for second in FOREIGN.values()}
    assert quoted <= set(re.findall('"[^"]*"', warnings[0].message))
    # The title is data.
    returned = {line.removeprefix("/ ") for line in texts["second_wordings"].splitlines()}
    assert returned == set(FOREIGN.values()) - {FOREIGN["title"]}


def test_other_language_changes_only_the_title() -> None:
    plain, fields = read_fields(PLAIN), read_fields(IN_FOREIGN)

    assert fields.pop("title") == f"Invoice / {FOREIGN['title']}"
    assert plain.pop("title") == "Invoice / e-Invoice"
    assert fields == plain


def list_drawable(second: str) -> list[str]:
    """Lists the wordings of a label in the `.po` files that the font of the tests has all letters of."""
    label = next(pair.second for pair in PAIRS if pair.second.is_known(f"/ {second}") or pair.second.is_known(second))
    printed = [wording.removeprefix("/ ") for wording in label.wordings[1:]]
    return [wording for wording in printed if wording.encode("cp1252", "ignore").decode("cp1252") == wording]


def test_wordings_of_a_file_give_no_warning() -> None:
    known = {name: (first, *list_drawable(second)) for name, (first, second) in WORDS.items()}
    words = {name: (wordings[0], wordings[1]) for name, wordings in known.items() if len(wordings) > 1}

    assert len(words) > len(WORDS) / 2
    assert not list_warnings(vary(words=words))


@pytest.mark.parametrize("name", NAMES)
def test_unknown_wording_beside_those_of_a_file_is_a_leftover(name: str) -> None:
    words = {other: (first, second) for other, (first, english) in WORDS.items() for second in list_drawable(english)}

    assert has_leftover(replace_second(name, "Ordinance", words), "Ordinance")


def test_repeated_wordings_are_returned_once() -> None:
    answer = read_complete(vary(words=FOREIGN_WORDS, rows=(GNOME, PAGE_BREAK, STAKE)))
    texts = {text.name: text.text for text in answer.variable_texts}

    second = texts["second_wordings"].splitlines()
    # The title is data.
    assert len(second) == len(WORDS) - 1


@pytest.mark.parametrize("name", NAMES)
def test_single_unknown_second_wording_is_a_leftover(name: str) -> None:
    assert has_leftover(replace_second(name, "Ordinance", {}), "Ordinance")


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("second", ["Cancelled", "Payment due", "CANCELLED", "Order paid"])
def test_statement_as_a_second_wording_is_a_leftover(name: str, second: str) -> None:
    assert has_leftover(replace_second(name, second, FOREIGN_WORDS), second)


@pytest.mark.parametrize("second", ["", "Ord 7", "Ord: x", "Ord (x)"])
@pytest.mark.parametrize("name", ["title", "number", "total"])
def test_second_wording_of_another_form_is_a_leftover(name: str, second: str) -> None:
    assert list_leftovers(replace_second(name, second, FOREIGN_WORDS))


def test_same_wording_at_two_labels_is_a_leftover() -> None:
    leftovers = list_leftovers(replace_second("issue", FOREIGN["due"], FOREIGN_WORDS))

    assert leftovers.count(f"/ {FOREIGN['due']}") == 2


@pytest.mark.parametrize("name", [name for name in NAMES if name != "title"])
def test_unknown_english_wording_is_a_leftover(name: str) -> None:
    assert has_leftover(replace_first(name, "Late fee"), "Late fee")


@pytest.mark.parametrize(
    ("name", "other"),
    [
        ("issue", "Payment due"),
        ("supply", "Invoice date"),
        ("due", "Delivery date"),
        ("customer", "Issuer"),
        ("total", "Sum"),
        ("sums", "Invoice total"),
        ("net", "Gross amount"),
        ("gross", "Amount"),
        ("basis", "VAT amount"),
        ("vat_amount", "VAT basis"),
        ("tax_number", "EU VAT number"),
    ],
)
def test_known_label_at_a_wrong_place_is_a_leftover(name: str, other: str) -> None:
    assert list_leftovers(replace_first(name, other))


@pytest.mark.parametrize("title", ["INVOICE", "Credit note", "Proforma", "Cancelled invoice", "Advance invoice"])
@pytest.mark.parametrize("words", [{}, FOREIGN_WORDS])
def test_unknown_title_has_no_kind(title: str, words: Words) -> None:
    _, second = {**WORDS, **words}["title"]
    changed = vary(words={**words, "title": (title, second)})
    fields = read_fields(changed)

    assert fields["title"] == f"{title} / {second}"
    assert "kind" not in fields
    assert "unknown_kind" in list_warnings(changed)


@pytest.mark.parametrize("title", ["Invoice 7", "Invoice:", "7"])
def test_title_with_a_number_is_a_leftover(title: str) -> None:
    assert has_leftover(replace_first("title", title), title)


@pytest.mark.parametrize("size", [TABLE, 17.5])
@pytest.mark.parametrize("text", ["Paid", "7"])
def test_text_behind_the_title_is_a_leftover(size: float, text: str) -> None:
    list_leftovers(vary(extra=((1, 157, 62, text, size),)))


def test_plain_document_has_no_warning() -> None:
    assert not list_warnings(PLAIN)


@pytest.mark.parametrize(
    "word", ["forma", "offer", "quotation", "receipt", "settled", "withdrawn", "expired", "amended"]
)
def test_word_about_the_state_is_a_leftover(word: str) -> None:
    second = f"Mock {word}"

    assert has_leftover(replace_second("title", second, FOREIGN_WORDS), second)
