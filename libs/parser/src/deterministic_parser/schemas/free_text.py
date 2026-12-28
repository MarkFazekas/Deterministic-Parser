"""Reads a block of free text without labels of its own, such as a name with its address."""

import re
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.spacing import SHORTEST_DISTANCE, measure_distance

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text

LETTER = r"[^\W\d_]"
# The colon of a label, as in "Fax: 23", "Fax:23" and "Phone 2: 23", but not in "c/o: Sam", "10:30", "mailto:" or "https://".
COLON = r"(?:(?<![0-9])(?<![cC]/[oO])(?<!mailto):(?!//)|(?<=[0-9]):(?![0-9]))"
# What stands before a word is not that of a web address, in which a label has no gaps.
NO_ADDRESS = r"(?<!@)(?<!\w\.)(?<!//)"
# Brackets behind other text belong to it, as in "Maple Ltd. (Tax number: 5)".
BRACKETS = r"\([^()]*\)"
UNKNOWN_LABEL = rf"^\(?(?:{BRACKETS}|(?!{BRACKETS}).)*?{COLON}"
# As a part of the font size.
SAME_SIZE = 0.05


def read_free_text(
    document: Document,
    name: str,
    lines: Sequence[Text],
    *,
    clear: Iterable[Label],
    tolerated: Iterable[Label] = (),
) -> bool:
    """Reads a block into a field of the document, or leaves all of it, and tells whether it is read.

    A block with a known label may be more than one text, so it stays a leftover. Any label of the schema counts at the
    start of a line if no word follows, as in "Total" and "Total: 17", but not in "Total Tools Ltd". The `clear` ones,
    which nobody writes into a name or an address, count anywhere. If a layout has them there all the same, they are
    `tolerated`: the line is read with a warning. So is one with a label that nobody knows, such as "Fax: 23".

    The lines have to be those that follow each other at the usual distance. Which these are depends on the layout,
    and `TextFlow` tells whether they go on at the next page.
    """
    refused = f"{_match_start(document.labels)}|{_match_anywhere(clear)}"
    found = [line.search(refused) for line in lines]
    if any(found) or not _is_even(lines):
        return False
    document.data.read(name, *lines)
    warn_about_labels(document, lines, tolerated)
    return True


def warn_about_labels(document: Document, lines: Iterable[Text], tolerated: Iterable[Label] = ()) -> None:
    """Warns about each line of a text that has something like "Fax: 23" in it, or one of the tolerated labels.

    `read_free_text` does it itself. This is for a text with other rules for known labels.
    """
    doubtful = f"{UNKNOWN_LABEL}|{_match_anywhere(tolerated)}"
    for line in lines:
        if line.search(doubtful):
            warn_about_line(document, line)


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


def _match_start(labels: Iterable[Label]) -> str:
    """Returns a pattern for a line that starts with a label, or is one. Its last signs may be missing."""
    beginnings = [re.sub(r"[\W_]+$", "", wording) for wording in _list_wordings(labels)]
    return rf"(?i:^(?:{_join(beginnings)})(?!\w|\s*{LETTER}))"


def _match_anywhere(labels: Iterable[Label]) -> str:
    """Returns a pattern for a label that is no part of a longer word or a web address, as in "@billto.example".

    A digit that touches it does not hide it.
    """
    wordings = _join(_list_wordings(labels))
    return rf"(?i:(?<!{LETTER}){NO_ADDRESS}(?:{wordings})(?!(?<=\w){LETTER}))"


def _list_wordings(labels: Iterable[Label]) -> list[str]:
    return [wording for label in labels for wording in label.wordings]


def _join(wordings: Iterable[str]) -> str:
    """Returns a pattern for one of some wordings, in which gaps do not count. Without any, nothing matches it."""
    squashed = ["".join(wording.split()) for wording in wordings]
    patterns = [r"\s*".join(map(re.escape, wording)) for wording in squashed]
    return "|".join(filter(None, patterns)) or r"(?!)"
