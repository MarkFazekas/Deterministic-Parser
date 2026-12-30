"""Tests of the rules that tell a word about the state of a document from the same word in a name."""

from typing import TYPE_CHECKING, Any
from unicodedata import normalize

import alza
import billsoft
import billzone
import nav_online
import pytest
import szamlazz_hu
from deterministic_parser.schemas.invoice.alza.v0001 import labels as alza_labels
from deterministic_parser.schemas.invoice.billsoft.v0001 import labels as billsoft_labels
from deterministic_parser.schemas.invoice.billzone.v0001 import labels as billzone_labels
from deterministic_parser.schemas.invoice.nav_online.v0001 import labels as nav_online_labels
from deterministic_parser.schemas.invoice.szamlazz_hu.v0001 import labels as szamlazz_hu_labels
from deterministic_parser.schemas.status_words import CLEAR, OTHER, ROLE, StatusWords

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import ModuleType

    type Changes = list[dict[str, Any]]
    type Change = Callable[[str], Changes]

MESSAGE = "unknown_message"
LABELS = (alza_labels, billsoft_labels, billzone_labels, nav_online_labels, szamlazz_hu_labels)


def change_szamlazz(line: str) -> Changes:
    name, _, tax = szamlazz_hu.PLAIN.seller
    _, *account = szamlazz_hu.PLAIN.bank
    return [
        {"seller": (name, line, tax)},
        {"buyer": (line, "9 Made-up Road")},
        {"bank": (f"{{bank}} {line}", *account)},
        {"contacts": (f"{{mail}} {line}, 31 Sample City",)},
    ]


def change_nav(line: str) -> Changes:
    return [
        {"seller": (*nav_online.PLAIN.seller, line)},
        {"buyer": (f"Buyer: {line}", "31 Pretend Road")},
    ]


def change_billsoft(line: str) -> Changes:
    """Changes the names, and the note of the program too."""
    tax, account, email = billsoft.PLAIN.seller_details
    number, _ = account.split(" (")
    return [
        {"seller_names": (line,)},
        {"buyer_address": (*billsoft.PLAIN.buyer_address, line)},
        {"seller_details": (tax, f"{number} ({line})", email)},
        {"program_note": line},
    ]


def change_alza(line: str) -> Changes:
    bank = alza.change_pair(alza.PLAIN.details, "bank_name", line)
    return [
        {"seller": line},
        {"buyer": (line,)},
        {"address": (line,)},
        {"place": ("00731", line)},
        {"details": bank},
    ]


def change_billzone(line: str) -> Changes:
    village, _ = billzone.PLAIN.address
    _, *account = billzone.PLAIN.bank
    return [
        {"address": (village, line)},
        {"buyer": (line,)},
        {"bank": (f"CARD - {line}", *account)},
    ]


def list_all(schema: ModuleType, change: Change, line: str) -> list[list[str]]:
    """Lists the warnings of the documents that have the line in one of the names."""
    documents = [schema.vary(**fields) for fields in change(line)]
    return list(map(schema.list_warnings, documents))


SCHEMAS = pytest.mark.parametrize(
    ("schema", "change"),
    [
        (szamlazz_hu, change_szamlazz),
        (nav_online, change_nav),
        (billsoft, change_billsoft),
        (alza, change_alza),
        (billzone, change_billzone),
    ],
)


@pytest.mark.parametrize("line", ["Invoice cancelled", "This invoice is void"])
@SCHEMAS
def test_clear_word_anywhere_in_a_name_warns(schema: ModuleType, change: Change, line: str) -> None:
    for warnings in list_all(schema, change, line):
        assert warnings == [MESSAGE]


@pytest.mark.parametrize("line", ["Final Test Ltd", "Copy Shop", "Credit Union Bank", "Paid Street"])
@SCHEMAS
def test_usual_word_in_a_name_has_no_warning(schema: ModuleType, change: Change, line: str) -> None:
    assert not any(list_all(schema, change, line))


@pytest.mark.parametrize("name", ["Avoid Ltd", "Invalidity Fund", "Paid Street 5"])
def test_only_whole_words_count(name: str) -> None:
    assert not StatusWords().is_stamp(name)


def change_method(method: str) -> list[str]:
    _, *details = szamlazz_hu.PLAIN.details
    changed = szamlazz_hu.vary(details=(("{method}", (method,)), *details))
    return szamlazz_hu.list_warnings(changed)


@pytest.mark.parametrize("method", ["Credit card", "Debit card", "Direct debit", "CREDIT TRANSFER"])
def test_usual_way_of_payment_has_no_warning(method: str) -> None:
    assert not change_method(method)


@pytest.mark.parametrize("method", ["Direct debit cancelled", "Credit", "Credit note"])
def test_state_beside_a_usual_way_of_payment_warns(method: str) -> None:
    assert change_method(method) == [MESSAGE]


def leave_out_accents(word: str) -> str:
    encoded = normalize("NFD", word).encode("ascii", "ignore")
    return encoded.decode()


@pytest.mark.parametrize("labels", LABELS)
@pytest.mark.parametrize("first", [CLEAR, OTHER])
def test_words_of_a_file_are_known_without_accents(labels: ModuleType, first: str) -> None:
    words = labels.LANGUAGES.list_words(ROLE, first)

    assert words
    for word in words:
        capitals = leave_out_accents(word).upper()
        assert labels.STATUS.is_in_sentence(f"It is {capitals}")
        # Only a clear one counts beside a name.
        assert labels.STATUS.is_stamp(f"Kim {word}") == (first == CLEAR)
