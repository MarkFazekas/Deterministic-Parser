"""Warns about words that say something about the state of a document, such as "cancelled", "void" and "paid".

A free text and a way of payment have no known wordings, so such a word there is read, but never without a warning. The
code has the English words. The words of another language can stand in the `.po` file of a schema, which may leave them
out, as the context `words about the state of the document` with the message `cancelled`, one word on each line.
"""

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.languages import Languages

ENGLISH = frozenset(
    (
        *("cancel", "canceled", "cancelled", "cancellation", "void", "voided", "invalid", "reversed", "reversal"),
        *("paid", "unpaid", "overdue", "refund", "refunded", "credit", "debit", "correction", "corrected"),
        *("copy", "duplicate", "draft", "sample", "specimen", "test", "proforma", "estimate", "quote", "reminder"),
        *("advance", "deposit", "final", "not", "forma", "offer", "quotation", "receipt"),
        *("settled", "withdrawn", "expired", "amended"),
    )
)
# The context and the message in a `.po` file.
IN_FILE = ("words about the state of the document", "cancelled")
# It is in many sentences.
USUAL_IN_SENTENCES = "not"
# The most words in a line that can be meant as a stamp, such as "This invoice has been cancelled".
SHORT = 5
CARD = re.compile(r"\b(?:credit|debit) card\b")


class StatusWords:
    """The words that a schema knows: the English ones, and those in its `.po` files."""

    def __init__(self, languages: Languages | None = None) -> None:
        """Takes the files of the schema, if it has some."""
        role, first = IN_FILE
        others = languages.list_words(role, first) if languages else ()
        self._words = ENGLISH.union(word.casefold() for word in others)

    def find_in(self, text: str) -> frozenset[str]:
        """Finds the words about the state of the document."""
        return self._words.intersection(_split(text))

    def is_in_sentence(self, text: str) -> bool:
        """Tells whether a sentence has such a word, such as "This invoice is void"."""
        return bool(self.find_in(text) - {USUAL_IN_SENTENCES})

    def is_alone(self, text: str) -> bool:
        """Tells whether a text has such words and no others."""
        words = set(_split(text))
        return bool(words) and words <= self.find_in(text)

    def warn_about_sentences(self, document: Document, lines: Iterable[Text]) -> None:
        """Warns about each line of a comment, a note or a unit that has such a word."""
        for line in lines:
            if self.is_in_sentence(line.text):
                _warn_about(document, line, line.text)

    def warn_about_prose(self, document: Document, lines: Iterable[Text]) -> None:
        """Warns about each short line of a long text, such as terms, that has such a word.

        A long line is a part of a paragraph, in which words such as "receipt" are usual.
        """
        self.warn_about_sentences(document, filter(_is_short, lines))

    def warn_about_lines(self, document: Document, lines: Iterable[Text]) -> None:
        """Warns about each line of a name or an address that has nothing but such words."""
        for line in lines:
            if self.is_alone(line.text):
                _warn_about(document, line, line.text)

    def warn_about_method(self, document: Document, *parts: Text) -> None:
        """Warns about a way of payment such as "Already settled" and "CREDIT NOTE", but not "Credit card"."""
        printed = " ".join(part.text for part in parts)
        if self.find_in(CARD.sub("", printed.casefold())):
            _warn_about(document, parts[0], printed)


def _is_short(line: Text) -> bool:
    return len(line.text.split()) <= SHORT


def _split(text: str) -> list[str]:
    """Lists the words of a text in small letters."""
    return re.findall(r"[^\W\d_]+", text.casefold())


def _warn_about(document: Document, place: Text, printed: str) -> None:
    message = f'"{printed}" may say something about the state of the invoice, such as that it is not valid.'
    document.warn("unknown_message", message, place)
