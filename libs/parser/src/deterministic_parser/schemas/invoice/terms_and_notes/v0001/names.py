"""Reads the names and addresses, which are free text without labels of their own."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.terms_and_notes.v0001.labels import CLEAR_LABELS, LABELS, has_label

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Document, Label, Text

LETTER = r"[^\W\d_]"


def _match(labels: Iterable[Label]) -> str:
    """Returns a pattern for one of the labels in any case. A digit or a sign that touches it does not hide it."""
    wordings = [re.escape(wording) for label in labels for wording in label.wordings]
    return f"(?i:(?<!{LETTER})(?:{'|'.join(wordings)})(?!{LETTER}))"


CLEAR = _match(CLEAR_LABELS)
# As in "Total EUR 17", but not in "Total Tools".
LABEL_WITH_DIGIT = rf"^[\W\d_]*{_match(LABELS)}.*[0-9]"
# The colon of a label, as in "Fax: 23" and "Fax:23", but not that of "https://", "10:30" and "c/o: Sam".
COLON = "(?<![0-9])(?<!/[oO]):(?!//)"
WARNING = '"{}" looks like a label with a value. It is returned as a part of the text around it.'


def read_name(document: Document, name: str, lines: Sequence[Text]) -> None:
    """Reads the lines of a name or an address.

    A label of the layout in them, or a wide gap, shows that they may be more than one text. Then they stay leftovers.
    A line that may start with an unknown label, such as "Fax: 23", is read with a warning.
    """
    if not lines or any(map(_is_doubtful, lines)):
        return
    document.data.read(name, *lines)
    for line in lines:
        if line.search(COLON) or line.search(LABEL_WITH_DIGIT):
            document.warn("labelled_line_in_text", WARNING.format(line.text), line)


def _is_doubtful(line: Text) -> bool:
    if line.search(CLEAR):
        return True
    return has_label(line) or not line.is_single
