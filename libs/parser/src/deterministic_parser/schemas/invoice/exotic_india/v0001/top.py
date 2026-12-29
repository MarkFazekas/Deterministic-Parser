"""Reads what is above the items: the title, a greeting, a message, and the number and the date of the invoice."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.free_text import read_free_text
from deterministic_parser.schemas.invoice.exotic_india.v0001.dates import parse_date
from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import (
    ROW_SIZE,
    WIDTH,
    is_word,
    is_wrapped,
)
from deterministic_parser.schemas.invoice.exotic_india.v0001.labels import (
    CLEAR_LABELS,
    GREETING,
    INVOICE_NUMBER,
    ITEMS,
    TITLE,
    claim_label,
    has_label,
)
from deterministic_parser.schemas.invoice.exotic_india.v0001.prose import Prose, find_prose

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.exotic_india.v0001.frame import Frame, Start

# From the top of one line to the top of the next.
NUMBER_LINE = 14.25
NUMBER_TO_DATE = 14.1
# The space behind a label without a number makes it stand further to the left.
EMPTY_NUMBER = 2.6
# A label in an unknown language, and the number behind it.
LABEL_AND_NUMBER = r"^\D*[^\W\d]\D*(?=\s\S+$)"
USUAL_MESSAGE = "We've got your order! Your world is about to look a whole lot better."
# A greeting without a name.
NOBODY = "there"


class Top(NamedTuple):
    """The parts that are at their places. A part that is not there, or not at its place, is empty."""

    prose: Prose
    number: Sequence[Text]
    date: Text | None


def find_top(start: Start, lines: Sequence[Text]) -> Top:
    """Finds the parts between the title and the heading of the items."""
    frame = start.frame
    for place, line in enumerate(lines):
        if _is_number(frame, line):
            number = _find_number(frame, lines[place:])
            following = lines[place + len(number) :]
            date = _find_date(frame, number, following)
            return Top(find_prose(start, lines[:place], line), number, date)
    return Top(Prose(), (), None)


def read_top(document: Document, start: Start, top: Top, *, is_foreign: bool) -> None:
    """Reads the parts."""
    claim_label(document, start.title, TITLE, is_foreign=is_foreign)
    claim_label(document, start.heading, ITEMS, is_foreign=is_foreign)
    if is_foreign:
        document.variable_text("greeting", *top.prose.greeting)
    elif top.prose.greeting:
        _read_greeting(document, top.prose.greeting)
    if top.prose.message:
        _read_message(document, top.prose.message)
    if top.number:
        _read_number(document, top.number, is_foreign=is_foreign)
    document.data.read("issue_date", top.date, convert=parse_date)


def _is_number(frame: Frame, line: Text) -> bool:
    return frame.is_single(line, ROW_SIZE) and frame.is_centered(line, EMPTY_NUMBER)


def _find_date(frame: Frame, number: Sequence[Text], following: Sequence[Text]) -> Text | None:
    """Finds the date, which stands right below the number."""
    if not number or not following:
        return None
    date = following[0]
    is_near = frame.is_at(number[-1], date, NUMBER_TO_DATE)
    return date if is_near and frame.is_prose(date) else None


def _find_number(frame: Frame, lines: Sequence[Text]) -> Sequence[Text]:
    """Finds the lines of the label and the number, which goes on only where a line has no space for it."""
    number = list(lines[:1])
    for before, line in pairwise(lines):
        if not _goes_on(frame, before, line):
            break
        number.append(line)
    return number if _is_whole(frame, number) else ()


def _goes_on(frame: Frame, before: Text, line: Text) -> bool:
    is_next = _is_number(frame, line) and frame.is_at(before, line, NUMBER_LINE)
    return is_next and is_wrapped(frame, before, line, WIDTH)


def _is_whole(frame: Frame, lines: Sequence[Text]) -> bool:
    """Tells whether every line stands in the middle; only a label without a number behind it need not."""
    is_label = [INVOICE_NUMBER.is_known(line.text) for line in lines]
    return is_label == [True] or all(map(frame.is_centered, lines))


def _read_message(document: Document, lines: Sequence[Text]) -> None:
    """Returns the message as variable text, and warns about another one, which may say that the invoice is void."""
    # A colon may stand between a label and its value, such as an amount due.
    printed = " ".join(line.text for line in lines)
    if ":" in printed or any(map(has_label, lines)):
        return
    document.variable_text("message", *lines)
    if printed != USUAL_MESSAGE:
        message = f'"{printed}" is not the usual message. It may contradict the invoice.'
        document.warn("unknown_message", message, lines[0])


def _read_greeting(document: Document, lines: Sequence[Text]) -> None:
    """Reads the name in a greeting such as "Hey Casey Example,"."""
    first, *others = lines
    word = first.find_words(GREETING)
    comma = lines[-1].search(",$")
    if word is None or word.left != first.left or comma is None:
        return
    *full, last = (first.leave_out(word), *others)
    name = [line for line in (*full, last.leave_out(comma)) if line]
    if _is_name(name):
        document.label(word, GREETING)
        document.fixed_text(comma, ",")
        read_free_text(document, "customer_name", name, clear=CLEAR_LABELS)


def _is_name(lines: Sequence[Text]) -> bool:
    printed = "".join(line.text for line in lines)
    name = "".join(filter(str.isalpha, printed))
    return name.casefold() not in {"", NOBODY}


def _has_digit(parts: Sequence[Text]) -> bool:
    return any(part.search("[0-9]") for part in parts)


def _read_number(document: Document, lines: Sequence[Text], *, is_foreign: bool) -> None:
    first, *others = lines
    if is_foreign:
        label = first.search(LABEL_AND_NUMBER)
        rest = first.leave_out(label) if label else None
        wording = label
    else:
        found = document.split_label(first, INVOICE_NUMBER)
        rest = found.rest if found else None
        wording = found.wording if found else None
    is_accepted = claim_label(document, wording, INVOICE_NUMBER, is_foreign=is_foreign)
    if not is_accepted or rest is None:
        return
    parts = (rest, *others) if rest else others
    # A second word may be the label of something else, and a word without a digit is no number, such as "Paid".
    if _has_digit(parts) and all(map(is_word, parts)):
        document.data.read("invoice_number", *parts)
