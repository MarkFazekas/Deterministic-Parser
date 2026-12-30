"""Tests of the notes and the name of the seller at the end of Invoice / Postal Services."""

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from checks import list_words
from deterministic_parser.schemas.invoice.postal_services.v0001.labels import SENTENCE_LABELS
from made_postal_services import BELOW_DAYS, BELOW_OFFICES, OFFICE_HEADERS, Drawn
from postal_services import (
    BOTH,
    PLAIN,
    describe_missing,
    find_top,
    is_noticed,
    list_leftovers,
    list_warnings,
    read_complete,
)

if TYPE_CHECKING:
    from deterministic_parser.schema import Label
    from made_postal_services import MadeInvoice

NOTES = ("note", "second_note")
# The number of the invoice is larger than the rest of its line. It stands below the other notes.
QUOTE = Drawn(2, 0, 7.2, "Please quote", size=8)
NUMBER = Drawn(2, 0, 60, "KW-7719")


def list_notes(invoice: MadeInvoice) -> list[str]:
    """Returns the lines of the notes, which are a text that may differ."""
    texts = read_complete(invoice).variable_texts
    notes = [text.text for text in texts if text.name == "payment_notes"]
    return "\n".join(notes).splitlines()


def quote(number: str) -> MadeInvoice:
    """Puts a line with the number of the invoice below the notes and moves the name of the seller down."""
    top = find_top(PLAIN, "second_note")
    line = QUOTE._replace(top=top + 12.4)
    large = NUMBER._replace(top=top + 10.8, text=number)
    return PLAIN.move("last_seller", down=12).add(line, large)


def leave_out_tables(invoice: MadeInvoice) -> MadeInvoice:
    """Leaves out both tables, so that the notes start at the top of the second page."""
    names = ("offices_title", *OFFICE_HEADERS, *BELOW_OFFICES, "days_label", "days_total")
    empty = replace(invoice, offices=(), days=())
    empty = empty.write(**dict.fromkeys(names, ""))
    down = 140 - find_top(empty, "note")
    for name in BELOW_DAYS:
        empty = empty.move(name, down=down)
    return empty


def test_number_in_the_notes() -> None:
    assert list_notes(quote("KW-7719"))[2:] == ["Please quote KW-7719"]


def test_other_number_in_the_notes() -> None:
    assert "KW-7718" in "\n".join(list_leftovers(quote("KW-7718")))


@BOTH
def test_notes_without_tables(invoice: MadeInvoice) -> None:
    changed = leave_out_tables(invoice)

    assert list_notes(changed) == [invoice.texts[name].text for name in NOTES]
    assert "no post offices and days of the post offices" in describe_missing(changed)
    for name in NOTES:
        changed = changed.move(name, down=8)
    assert is_noticed(changed)


@BOTH
def test_no_notes(invoice: MadeInvoice) -> None:
    changed = invoice.write(note="", second_note="")
    changed = changed.move("last_seller", down=-26)

    assert not list_notes(changed)
    assert not list_warnings(changed)


@BOTH
@pytest.mark.parametrize("name", ["note", "second_note", "last_seller"])
@pytest.mark.parametrize("down", [-5, 5])
def test_note_at_another_place(invoice: MadeInvoice, name: str, down: float) -> None:
    assert list_leftovers(invoice.move(name, down=down))


@pytest.mark.parametrize(
    "line", ["Payment deadline: 17", "See the invoice grand total", "Pay it, payment deadline: 17"]
)
def test_label_in_a_note(line: str) -> None:
    assert line in "\n".join(list_leftovers(PLAIN.write(note=line)))


@pytest.mark.parametrize("label", SENTENCE_LABELS)
def test_words_of_a_label_in_a_note(label: Label) -> None:
    for words in list_words(label):
        line = f"See the {words}."
        changed = PLAIN.write(note=line)

        assert line in list_notes(changed)
        assert list_warnings(changed) == ["labelled_line_in_text"]


@BOTH
def test_other_seller_at_the_end(invoice: MadeInvoice) -> None:
    assert "Other Couriers Ltd." in list_leftovers(invoice.write(last_seller="Other Couriers Ltd."))
