"""Claims the labels, and decides at the end what happens to their second wordings.

Only a known English wording says what a label means, so an unknown one is always a leftover. The second wording is one
of these:

- All of them are known, from the samples or a `.po` file. Then they are claimed like any label.
- None of them is. Then the document is in a second language that the schema does not know. They are returned together
  as one variable text, with one warning for the whole document that repeats them, because a warning for each label
  would hide all others. A wording that is not a translation stays a leftover: one with a word such as "cancelled" or
  with a label of the schema, one at two labels, and one that differs from the other of the same label.
- Some are known and others not. Then the unknown ones say something else and are leftovers.
"""

import re
from collections import defaultdict
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billzone.v0001.labels import CLEAR_LABELS, TITLE
from deterministic_parser.schemas.invoice.billzone.v0001.places import is_near

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billzone.v0001.labels import Pair

# The gap between the two wordings, as a part of the font size.
LONGEST_GAP = 0.4
# Between the lower edges of the two wordings, in points.
SAME_BOTTOM = 1.5
MOST_LETTERS = 60
# No label of the layout has a digit, a colon or brackets.
WORDING = re.compile(rf"/?\s?[^\W\d_][^\d_:;()]{{0,{MOST_LETTERS}}}")
# They say something about the document and are no translation of a label.
STATUS_WORDS = frozenset(
    (
        *("cancel", "canceled", "cancelled", "cancellation", "void", "voided", "invalid", "reversed", "reversal"),
        *("paid", "unpaid", "overdue", "refund", "refunded", "credit", "debit", "correction", "corrected"),
        *("copy", "duplicate", "draft", "sample", "specimen", "test", "proforma", "estimate", "quote", "reminder"),
        *("advance", "deposit", "final", "not", "forma", "offer", "quotation", "receipt"),
        *("settled", "withdrawn", "expired", "amended"),
    )
)


class Second(NamedTuple):
    """The second wording of a label."""

    pair: Pair
    text: Text

    @property
    def is_known(self) -> bool:
        """Tells whether it is the one of the samples or of a `.po` file."""
        return self.pair.second.is_known(self.text.text)

    @property
    def wording(self) -> str:
        """The words behind the slash."""
        return self.text.text.removeprefix("/").strip()


class Reader:
    """Reads labels with two wordings, and remembers the second ones until all of them are found."""

    def __init__(self, document: Document) -> None:
        """Takes the document."""
        self.document = document
        self._seconds: list[Second] = []

    def claim(self, region: Text, pair: Pair) -> bool:
        """Claims a label whose second wording stands behind the English one, if the region has nothing else."""
        first = find_first(region, pair)
        if first is None:
            return False
        return self.claim_both(first, region.leave_out(first), pair)

    def claim_both(self, first: Text, second: Text, pair: Pair) -> bool:
        """Claims the English wording of a label, and remembers the second one."""
        if not is_wording(second):
            return False
        if not self.document.label(first, pair.first):
            return False
        self.remember(second, pair)
        return True

    def remember(self, second: Text, pair: Pair) -> None:
        """Remembers a second wording that is not claimed yet."""
        self._seconds.append(Second(pair, second))

    def claim_seconds(self) -> Sequence[Text]:
        """Claims the second wordings that are translations, but not that of the title, and returns all of them."""
        accepted = [second for second in self._seconds if second.is_known]
        is_foreign = not accepted
        if is_foreign:
            accepted = _find_translations(self._seconds)
        labels = [second for second in accepted if second.pair != TITLE]
        if is_foreign:
            self._return_translations(labels)
            self._warn_about(accepted)
        else:
            for second in labels:
                self.document.label(second.text, second.pair.second)
        return [each.text for each in accepted]

    def _return_translations(self, seconds: Sequence[Second]) -> None:
        """Returns each wording once. Other pages and the footer repeat some of them."""
        firsts: dict[str, Text] = {}
        for _, text in seconds:
            if firsts.setdefault(text.text, text) != text:
                self.document.fixed_text(text, text.text)
        self.document.variable_text("second_wordings", *firsts.values())

    def _warn_about(self, seconds: Sequence[Second]) -> None:
        printed = dict.fromkeys(second.wording for second in seconds)
        if printed:
            listed = ", ".join(f'"{wording}"' for wording in printed)
            message = f"The labels have a second wording that the schema does not know. Only the English one says what a label means, so check that these are its translations: {listed}."
            self.document.warn("unknown_second_wordings", message)


def find_first(region: Text, pair: Pair) -> Text | None:
    """Finds the English wording of a label, if it stands at the start of a region right before the second one."""
    first = region.find_words(pair.first)
    if first is None or not first.is_single:
        return None
    second = region.leave_out(first)
    if not second or not second.text.startswith("/"):
        return None
    gap = second.left - first.right
    is_smaller = second.size < first.size
    is_beside = 0 < gap <= LONGEST_GAP * first.size
    is_level = is_near(first.bottom, second.bottom, SAME_BOTTOM)
    return first if is_smaller and is_beside and is_level else None


def is_wording(text: Text) -> bool:
    """Tells whether a text has the form of a label."""
    if not text or not text.is_single:
        return False
    return WORDING.fullmatch(text.text) is not None


def _find_translations(seconds: Sequence[Second]) -> list[Second]:
    """Finds the wordings that nothing shows to be something else than the translation of one label."""
    wordings = defaultdict(set)
    pairs = defaultdict(set)
    for pair, text in seconds:
        wordings[pair].add(text.text)
        pairs[text.text].add(pair)
    return [
        second
        for second in seconds
        if len(wordings[second.pair]) == 1
        and len(pairs[second.text.text]) == 1
        and not has_clear_label(second.text)
        and not find_status_words(second.text.text)
    ]


def has_clear_label(text: Text) -> bool:
    """Tells whether a text has a label that nobody writes into another text."""
    return any(text.find_words(label, any_case=True) for label in CLEAR_LABELS)


def list_words(text: str) -> list[str]:
    """Lists the words of a text in small letters."""
    return re.findall(r"[^\W\d_]+", text.casefold())


def find_status_words(text: str) -> frozenset[str]:
    """Finds the words about the state of the document."""
    return STATUS_WORDS.intersection(list_words(text))
