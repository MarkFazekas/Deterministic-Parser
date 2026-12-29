"""Finds lines of free texts that may be a label with a value which has come into the text."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.free_text import warn_about_line
from deterministic_parser.schemas.invoice.stripe.v0001.labels import LABELS

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Label, Text


def is_label(line: Text) -> bool:
    """Tells whether a line is nothing but a known label."""
    return any(label.resembles(line.text) for label in LABELS)


def starts_with_label(line: Text, labels: Iterable[Label] = LABELS) -> bool:
    """Tells whether a line starts with a known label, in upper or lower case."""
    return any(_starts_with(line, label) for label in labels)


def warn_about(document: Document, lines: Iterable[Text]) -> None:
    """Warns about lines that are returned as a part of a text."""
    for line in lines:
        warn_about_line(document, line)


def _starts_with(line: Text, label: Label) -> bool:
    found = line.find_words(label, any_case=True)
    return found is not None and found.left == line.left
