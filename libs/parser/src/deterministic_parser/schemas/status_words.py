"""Warns about words that say something about the state of a document, such as "cancelled", "void" and "paid".

A free text and a way of payment have no known wordings, so such a word there is read, with a warning. The
code has the English words. The words of another language can stand in the `.po` file of a schema, which may leave them
out, as the context `words about the state of the document`, one word on each line: the clear ones with the message
`cancelled`, and the others with the message `paid`.
"""

import re
from typing import TYPE_CHECKING
from unicodedata import combining, normalize

if TYPE_CHECKING:
    from collections.abc import Iterable

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.languages import Languages

# Nobody has them in a name or an address.
CLEAR_ENGLISH = frozenset(("canceled", "cancelled", "void", "voided", "invalid"))
# A name can have them, such as "Final Test Ltd".
OTHER_ENGLISH = frozenset(
    (
        *("cancel", "cancellation", "reversed", "reversal"),
        *("paid", "unpaid", "overdue", "refund", "refunded", "credit", "debit", "correction", "corrected"),
        *("copy", "duplicate", "draft", "sample", "specimen", "test", "proforma", "estimate", "quote", "reminder"),
        *("advance", "deposit", "final", "not", "forma", "offer", "quotation", "receipt"),
        *("settled", "withdrawn", "expired", "amended"),
    )
)
# The context and the two messages in a `.po` file.
ROLE = "words about the state of the document"
CLEAR = "cancelled"
OTHER = "paid"
# It is in many sentences.
USUAL_IN_SENTENCES = "not"
# The most words in a line that can be meant as a stamp, such as "This invoice has been cancelled".
SHORT = 5
USUAL_METHOD = re.compile(r"\b(?:(?:credit|debit) card|direct debit|credit transfer)\b")


class StatusWords:
    """The words that a schema knows: the English ones, and those in its `.po` files."""

    def __init__(self, languages: Languages | None = None) -> None:
        """Takes the files of the schema, if it has some."""
        self._clear = CLEAR_ENGLISH | _read(languages, CLEAR)
        self._words = self._clear | OTHER_ENGLISH | _read(languages, OTHER)

    def find_in(self, text: str) -> frozenset[str]:
        """Finds the words about the state of the document."""
        return self._words.intersection(_split(text))

    def is_in_sentence(self, text: str) -> bool:
        """Tells whether a sentence has such a word, such as "This invoice is void"."""
        return bool(self.find_in(text) - {USUAL_IN_SENTENCES})

    def is_stamp(self, text: str) -> bool:
        """Tells whether a name has a clear word, such as "Invoice cancelled", or nothing but words such as "Paid"."""
        words = set(_split(text))
        if words.isdisjoint(self._clear):
            return bool(words) and words <= self._words
        return True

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
        """Warns about each line of a name or an address that can be meant as a stamp."""
        for line in lines:
            if self.is_stamp(line.text):
                _warn_about(document, line, line.text)

    def warn_about_items(self, document: Document, lines: Iterable[Text]) -> None:
        """Warns about each line of the name of an item that has a clear word. An item can be a deposit or a sample."""
        for line in lines:
            if not self._clear.isdisjoint(_split(line.text)):
                _warn_about(document, line, line.text)

    def warn_about_method(self, document: Document, *parts: Text) -> None:
        """Warns about a way of payment such as "Already settled" and "CREDIT NOTE", but not "Credit card" and "Direct debit"."""
        printed = " ".join(part.text for part in parts)
        if self.find_in(USUAL_METHOD.sub("", printed.casefold())):
            _warn_about(document, parts[0], printed)


def _read(languages: Languages | None, first: str) -> frozenset[str]:
    words = languages.list_words(ROLE, first) if languages else ()
    return frozenset(map(_simplify, words))


def _is_short(line: Text) -> bool:
    return len(line.text.split()) <= SHORT


def _split(text: str) -> list[str]:
    """Lists the words of a text in small letters without accents."""
    return re.findall(r"[^\W\d_]+", _simplify(text))


def _simplify(text: str) -> str:
    """Leaves out the accents too, because capitals are often printed without them."""
    letters = normalize("NFD", text.casefold())
    return "".join(letter for letter in letters if not combining(letter))


def _warn_about(document: Document, place: Text, printed: str) -> None:
    message = f'"{printed}" may say something about the state of the invoice, such as that it is not valid.'
    document.warn("unknown_message", message, place)
