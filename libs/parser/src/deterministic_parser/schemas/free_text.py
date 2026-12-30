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
# A currency behind a number makes it an amount. They are written as here, so "Top Floor" has none.
CURRENCY = rf"(?:{'|'.join((*CODES, 'Ft', 'Kč', 'zł', 'kr', 'Rs', 'Rp', '[Ee]uros?'))})(?!{LETTER})"
# A year behind the next word makes it a date, as in "8 May 2031".
OTHER_WORD = rf"(?!{CURRENCY}){LETTER}++(?![^\w\s]?\s+[0-9]{{4}}(?![0-9]))"
# The number of a flat or a hall, as in "Unit 5", "Unit 5B, Dock Road" and "Unit 31-33 Dock Road". It is no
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
    "Total Tools Ltd" is a name. The `clear` ones, which nobody
    writes into a name or an address, count anywhere, unless they are `usual` in this layout: then they cause a
    warning. So does a label that nobody knows, such as "Fax: 23".

    The lines have to be those that follow each other at the usual distance. Which these are depends on the layout,
    and `TextFlow` tells whether they go on at the next page.
    """
    start = _match_start(document.labels)
    refused = rf"{start}(?!{NAME_GOES_ON}|{SHORT_NUMBER})|{_match_anywhere(clear)}"
    found = [line.search(refused) for line in lines]
    if any(found) or not _is_even(lines):
        return False
    document.data.read(name, *lines)
    before_digit = rf"{start}(?!\w).*[0-9]"
    _warn_about(document, lines, f"{before_digit}|{_match_doubt(usual)}")
    return True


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
    return f"{colon}|{_match_anywhere(usual.labels)}"


def _match_start(labels: Iterable[Label]) -> str:
    """Returns a pattern for a label at the start of a line. Signs may stand before it, and its last ones be missing."""
    beginnings = [re.sub(r"[\W_]+$", "", wording) for wording in _list_wordings(labels)]
    return rf"^[\W_]*(?i:{_join(beginnings)})"


def _match_anywhere(labels: Iterable[Label]) -> str:
    """Returns a pattern for a label that is no part of a longer word or a web address.

    A digit that touches it does not hide it. In a web address it has no gaps, and no value behind it.
    """
    wordings = _list_wordings(labels)
    in_address = rf"(?:{_join(wordings, gap='')})(?!{PRINTED_VALUE})"
    before = rf"(?<!{LETTER})(?:{NO_ADDRESS}|(?!{in_address}))"
    return rf"(?i:{before}(?:{_join(wordings)})(?!(?<=\w){LETTER}))"


def _list_wordings(labels: Iterable[Label]) -> list[str]:
    return [wording for label in labels for wording in label.wordings]


def _join(wordings: Iterable[str], gap: str = r"\s*") -> str:
    """Returns a pattern for one of some wordings, with any gaps or those given. Without a wording, nothing matches."""
    squashed = ["".join(wording.split()) for wording in wordings]
    patterns = [gap.join(map(re.escape, wording)) for wording in squashed]
    return "|".join(filter(None, patterns)) or r"(?!)"
