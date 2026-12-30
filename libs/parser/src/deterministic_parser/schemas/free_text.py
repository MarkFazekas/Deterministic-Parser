"""Reads a block of free text without labels of its own, such as a name with its address."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.currencies import CODES
from deterministic_parser.schemas.spacing import SHORTEST_DISTANCE, measure_distance

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text

LETTER = r"[^\W\d_]"
# Not that of "10:30", "c/o: Sam", "mailto:" and "https://".
WORD_COLON = r"(?<![0-9])(?<![cC]/[oO])(?<!mailto):(?!//)"
NUMBER_COLON = "(?<=[0-9]):(?![0-9]{2}(?![0-9]))|(?<=[0-9]{3}):"
# The colon of a label, as in "Fax: 23", "Fax:23" and "Phone 2: 23".
COLON = f"(?:{WORD_COLON}|{NUMBER_COLON})"
# Brackets behind other text, as in "Maple Ltd. (Tax number: 5)".
BRACKETS = r"\([^()]*\)"
COLON_OUTSIDE_BRACKETS = rf"^\(?(?:{BRACKETS}|(?!{BRACKETS}).)*?{COLON}"
# What stands before a word that is not in a web address.
NO_ADDRESS = r"(?<!@)(?<!\w\.)(?<!//)"
# A value behind a label, which a part of a web address does not have.
PRINTED_VALUE = r"[:#]?(?:\s+\S*[0-9]|[0-9]+(?!\S))"
# What follows a usual word in a name or an address, as in "Total Tools", "Total & Sons", "Total-Tools", "Total, Sam",
# "Total - Tools", "Total's" and "total@hut.example".
NAME_GOES_ON = rf"\w|\s*&|[@.'\u2019]{LETTER}|\s*[,\u2013\u2014-]?\s*{LETTER}"
# A currency behind a number makes it an amount. Only these spellings count, so "Top Floor" has none. A line with another
# spelling is read with a warning.
SIGNS = (
    "Ft",
    "ft",
    "huf",
    "Kč",
    "Kc",
    "zł",
    "kr",
    "lei",
    "Lei",
    "Rs",
    "Rp",
    "eur",
    "usd",
    "Euro",
    "Euros",
    "euro",
    "euros",
)
CURRENCIES = "|".join((*CODES, *SIGNS))
CURRENCY = f"(?:{CURRENCIES})(?!{LETTER})"
# A year behind the next word makes it a date, as in "8 May 2031".
OTHER_WORD = rf"(?!{CURRENCY}){LETTER}++(?![^\w\s]?\s+[0-9]{{4}}(?![0-9]))"
# The number of a flat or a hall, as in "Unit 5, Dock Road", "Hall 31-33" and "Unit 31-33 Dock Road". It is no
# amount, no date and no long number.
SHORT_NUMBER = rf"\s+[0-9]{{1,4}}(?:-[0-9]{{1,4}})?{LETTER}?(?:[.,]?$|,?\s+{OTHER_WORD})"
# As a part of the font size.
SAME_SIZE = 0.05


class Usual(NamedTuple):
    """What the names and addresses of a layout have, so that it is no reason to leave them."""

    # Known labels that are read with a warning.
    labels: Iterable[Label] = ()
    # Whether a colon in brackets behind other text causes no warning, as in "Maple Ltd. (Tax number: 5)".
    has_brackets: bool = False
    # Known labels that a note can have in its sentences, as in "Please quote the invoice number". They are read with a
    # warning, unless a colon behind one shows that it is a label with a value.
    in_sentences: Iterable[Label] = ()


NOTHING_KNOWN = Usual()


def read_free_text(
    document: Document,
    name: str,
    lines: Sequence[Text],
    *,
    clear: Iterable[Label],
    usual: Usual = NOTHING_KNOWN,
) -> bool:
    """Reads a block into a field of the document, or leaves all of it, and tells whether it is read.

    A block with a known label may be more than one text, so it stays a leftover. Any label of the schema counts at the
    start of a line if no word follows, as in "Total" and "Total: 17". If a word and a digit follow, as in
    "Total USD 61", or a short number without a colon, as in "Unit 5, Dock Road", the line is read with a warning.
    "Total Tools Ltd" is a name. The `clear` ones, which nobody writes into a name or an address, count anywhere, also
    with a short number, unless they are `usual` in this layout: then they cause a warning. So does a label that nobody
    knows, such as "Fax: 23". A note can have labels that count only with a colon, see `Usual`.

    The lines have to be those that follow each other at the usual distance. Which these are depends on the layout,
    and `TextFlow` tells whether they go on at the next page.
    """
    is_refused = has_known_label(document, lines, clear=clear, usual=usual)
    if is_refused or not _is_even(lines):
        return False
    document.data.read(name, *lines)
    start = _match_start(document.labels)
    doubtful = rf"{start}(?!\w).*[0-9]|{_match_doubt(usual)}"
    _warn_about(document, lines, doubtful)
    return True


def has_known_label(
    document: Document, lines: Iterable[Text], *, clear: Iterable[Label], usual: Usual = NOTHING_KNOWN
) -> bool:
    """Tells whether a line has a label for which `read_free_text` leaves the block.

    `read_free_text` does it itself. This is for a text that is no field of the document.
    """
    any_label = rf"{_match_start(document.labels)}(?!{NAME_GOES_ON}|{SHORT_NUMBER})"
    # No short number excuses these, also if the layout prints them with a colon.
    clear_label = rf"{_match_start(clear)}(?!{NAME_GOES_ON})|{_match_anywhere(clear)}"
    refused = f"{any_label}|{clear_label}"
    if any(line.search(refused) for line in lines):
        return True
    return has_label_with_colon(lines, usual.in_sentences)


def has_label_with_colon(lines: Iterable[Text], labels: Iterable[Label]) -> bool:
    """Tells whether a line has one of the labels anywhere with a colon behind it, as in "Sam, due date: 5"."""
    # Also with the point of the label, as in "Tax no.: 5".
    with_colon = rf"{_match_in_sentence(labels)}[^\w\s]?\s*:"
    return any(line.search(with_colon) for line in lines)


def warn_about_labels_in_sentences(document: Document, lines: Iterable[Text], labels: Iterable[Label]) -> None:
    """Warns about each line that has one of the labels anywhere, but not about a label that nobody knows."""
    _warn_about(document, lines, _match_in_sentence(labels))


def warn_about_labels(document: Document, lines: Iterable[Text], usual: Usual = NOTHING_KNOWN) -> None:
    """Warns about each line of a text that has something like "Fax: 23" in it, or one of the usual labels.

    `read_free_text` does it itself. This is for a text with other rules for known labels.
    """
    _warn_about(document, lines, _match_doubt(usual))


def warn_about_line(document: Document, line: Text) -> None:
    """Warns about a line that is read as a part of a text, although it may be a label with a value."""
    message = f'"{line.text}" looks like a label with a value. It is returned as a part of the text around it.'
    document.warn("labelled_line_in_text", message, line)


def _is_even(lines: Sequence[Text]) -> bool:
    """Tells whether nothing shows that the lines are of several texts: no gap, small print or crowded line."""
    sizes = [line.size for line in lines]
    smallest = min(sizes, default=0)
    is_same_size = smallest >= (1 - SAME_SIZE) * max(sizes, default=0)
    distances = [measure_distance(*pair) for pair in pairwise(lines)]
    is_crowded = any(distance < SHORTEST_DISTANCE for distance in distances)
    return is_same_size and not is_crowded and all(line.is_single for line in lines)


def _warn_about(document: Document, lines: Iterable[Text], doubtful: str) -> None:
    for line in lines:
        if line.search(doubtful):
            warn_about_line(document, line)


def _match_doubt(usual: Usual) -> str:
    colon = COLON_OUTSIDE_BRACKETS if usual.has_brackets else COLON
    in_sentence = _match_in_sentence(usual.in_sentences)
    return f"{colon}|{_match_anywhere(usual.labels)}|{in_sentence}"


def _match_start(labels: Iterable[Label]) -> str:
    """Returns a pattern for a label at the start of a line. Signs may stand before it, and its last ones be missing."""
    return rf"^[\W_]*(?i:{_join(_list_words(labels))})"


def _match_in_sentence(labels: Iterable[Label]) -> str:
    """Returns a pattern for the words of a label that are no part of longer ones. Its signs, as a colon, do not count.

    A digit that touches it does not hide it.
    """
    return rf"(?i:(?<!{LETTER})(?:{_join(_list_words(labels))})(?!{LETTER}))"


def _match_anywhere(labels: Iterable[Label]) -> str:
    """Returns a pattern for a label that is no part of a longer word or a web address.

    A digit that touches it does not hide it. In a web address it has no gaps, and no value behind it.
    """
    # Without the slash before a second language.
    wordings = [re.sub(r"^[\W_]+(?=\w)", "", wording) for wording in _list_wordings(labels)]
    in_address = rf"(?:{_join(wordings, gap='')})(?!{PRINTED_VALUE})"
    before = rf"(?<!{LETTER})(?:{NO_ADDRESS}|(?!{in_address}))"
    return rf"(?i:{before}(?:{_join(wordings)})(?!(?<=\w){LETTER}))"


def _list_wordings(labels: Iterable[Label]) -> list[str]:
    return [wording for label in labels for wording in label.wordings]


def _list_words(labels: Iterable[Label]) -> list[str]:
    """Returns the wordings without the signs around them, such as a colon or the slash of a second language."""
    return [re.sub(r"^[\W_]+|[\W_]+$", "", wording) for wording in _list_wordings(labels)]


def _join(wordings: Iterable[str], gap: str = r"\s*") -> str:
    """Returns a pattern for one of some wordings, with any gaps or those given. Without a wording, nothing matches."""
    squashed = ["".join(wording.split()) for wording in wordings]
    patterns = [gap.join(map(re.escape, wording)) for wording in squashed]
    return "|".join(filter(None, patterns)) or r"(?!)"
