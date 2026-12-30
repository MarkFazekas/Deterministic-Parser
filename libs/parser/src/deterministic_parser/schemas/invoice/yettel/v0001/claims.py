"""Claims the texts of one document: labels by their wording or their place, and repeated texts."""

import re
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.invoice.yettel.v0001.free_texts import FreeTexts

if TYPE_CHECKING:
    from collections.abc import Iterable
    from datetime import date

    from deterministic_parser.schema import Document, Label, Text
    from deterministic_parser.schemas.invoice.yettel.v0001.labels import Pair


class Halves(NamedTuple):
    """The two wordings of a printed label."""

    first: Text
    english: Text


def split_pair(printed: Text, pair: Pair) -> Halves | None:
    """Splits a label such as "Date of bill/Invoice date" before its English wording, which is always known."""
    words = map(re.escape, pair.english.wordings[0].split())
    wording = r"\s".join(words)
    english = printed.search(f"{wording}$")
    if english is None:
        return None
    first = printed.leave_out(english)
    return Halves(first, english) if first else None


class Claims:
    """Claims the texts of one document."""

    def __init__(self, document: Document, printed: Iterable[Text], symbol: str) -> None:
        """Takes texts that are labels by their place, which tell the language, and the currency behind some labels."""
        self.document = document
        self.texts = FreeTexts(document)
        self.is_foreign = document.is_foreign(printed)
        # It is read before the settlement, whose payments cannot be later.
        self.issue_date: date | None = None
        self.billing_id: str | None = None
        # The first and the last day of the invoice, in which those of the items are.
        self.period: tuple[date, date] | None = None
        self._symbol = symbol
        self._roles: dict[str, str] = {}

    def label(self, text: Text, label: Label) -> bool:
        """Claims a label, and tells whether what belongs to it can be read.

        In an unknown language the place says what it is. Then a text with a digit is no label, and neither is one
        that is already the label of something else. A label that is printed again causes no second warning.
        """
        if not self.is_foreign:
            return self.document.label(text, label)
        if not text or text.search("[0-9]"):
            return False
        words = _join_lines(text.text)
        role = self._roles.get(words)
        if role is not None:
            return role == label.role and self.document.fixed_text(text, words)
        is_claimed = self.document.label_by_place(text, label)
        if is_claimed:
            self._roles[words] = label.role
        return is_claimed

    def pair(self, printed: Text, pair: Pair) -> bool:
        """Claims a label in two languages."""
        halves = split_pair(printed, pair)
        if halves is None or not self.label(halves.first, pair.first):
            return False
        return self.document.label(halves.english, pair.english)

    def priced(self, printed: Text, label: Label) -> bool:
        """Claims a label with the currency behind it, such as "Total Ft"."""
        symbol = printed.search(r"\S+$")
        if symbol is None or symbol.text != self._symbol:
            return False
        is_label = self.label(printed.leave_out(symbol), label)
        return is_label and self.repeat(symbol, self._symbol)

    def require(self, text: Text, label: Label) -> None:
        """Claims a label, without which nobody knows what the next lines are."""
        if not self.label(text, label):
            raise unexpected(text)

    def require_priced(self, text: Text, label: Label) -> None:
        """Claims a label with a currency, without which nobody knows what the numbers of its column are."""
        if not self.priced(text, label):
            raise unexpected(text)

    def repeat(self, text: Text, wording: str) -> bool:
        """Claims a text that the document has printed before, maybe with other line breaks."""
        words = _join_lines(text.text)
        return words == _join_lines(wording) and self.document.fixed_text(text, words)

    def require_repeated(self, text: Text, wording: str) -> None:
        """Claims what a table repeats, such as a phone number. If it is another one, the rows belong together no more."""
        if not self.repeat(text, wording):
            raise unexpected(text)


def _join_lines(text: str) -> str:
    return " ".join(text.split())


def unexpected(text: Text) -> SchemaError:
    """Makes the error about a line that does not belong to its place."""
    return SchemaError(f'"{text.text}" is not expected at its place on page {text.page}')
