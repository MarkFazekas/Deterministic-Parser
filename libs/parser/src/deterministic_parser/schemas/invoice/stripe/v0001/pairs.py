"""Splits lines that have a label at the left and a text beside it, such as the numbers and the bank details."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.stripe.v0001.frame import LINE

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame

# In units of the usual font size.
# Between the longest label and the texts beside the labels.
NARROWEST_GAP = 0.6
LABEL_GAP = 0.72
# A line that is full in the middle of a word has less space than this, which is a letter.
LETTER = 0.65


class Side(NamedTuple):
    """The lines of a label or of the text beside it, and the place where they end at the latest."""

    lines: list[Text]
    limit: float


class Pair(NamedTuple):
    """The lines of a label and those of the text beside it."""

    label: list[Text]
    text: list[Text]


class PairReader:
    """Knows the places of the labels and of the texts beside them."""

    def __init__(self, frame: Frame, start: float, end: float) -> None:
        """Takes the left edge of the texts, and the place where they end at the latest."""
        self._frame = frame
        self._start = start
        self._end = end

    def group(self, lines: Iterable[Text]) -> list[Pair]:
        """Puts the lines of each pair together, until one is not certain."""
        pairs: list[Pair] = []
        above: Text | None = None
        for line in lines:
            is_near = above is None or self._frame.is_below(above, line, LINE)
            if not is_near or not self._add(pairs, line):
                break
            above = line
        return pairs

    def _add(self, pairs: list[Pair], line: Text) -> bool:
        """Starts a pair with a line, or continues the last one, and tells whether that is certain."""
        middle = self._start - self._frame.scale(NARROWEST_GAP / 2)
        label = line.within(right=middle)
        text = line.within(left=middle)
        if not self._is_clear(label, text):
            return False
        last = pairs[-1] if pairs else None
        if last and self._is_continued(last, label, text):
            return self._continue(last, label, text)
        if not label or not text:
            return False
        pairs.append(Pair([label], [text]))
        return True

    def _is_clear(self, label: Text, text: Text) -> bool:
        """Tells whether each part that is there stands at its place, and the label does not touch the text."""
        label_end = self._start - self._frame.scale(NARROWEST_GAP)
        if label and not self._frame.is_text_between(label, self._frame.left, label_end):
            return False
        return not text or self._frame.is_text_between(text, self._start, self._end)

    def _continue(self, pair: Pair, label: Text, text: Text) -> bool:
        """Adds a line to the last pair, if every part of it is the rest of the one right above."""
        depth = max(map(len, pair))
        sides = zip(self._list_sides(pair), (label, text), strict=True)
        used = [side for side in sides if side[1]]
        depths = {len(side.lines) for side, _ in used}
        are_rests = [self._is_rest(*side) for side in used]
        if depths != {depth} or not all(are_rests):
            return False
        for side, part in used:
            side.lines.append(part)
        return True

    def _is_rest(self, side: Side, part: Text) -> bool:
        return self._frame.is_wrapped(side.lines[-1], part, side.limit)

    def _list_sides(self, pair: Pair) -> tuple[Side, Side]:
        label_end = self._start - self._frame.scale(LABEL_GAP)
        return Side(pair.label, label_end), Side(pair.text, self._end)

    def _is_continued(self, pair: Pair, label: Text, text: Text) -> bool:
        """Tells whether a line is no pair of its own.

        If it has both parts, both must have been broken inside a word, which fills its line.
        """
        if not label or not text:
            return True
        if len(pair.label) != len(pair.text):
            return False
        label_side, text_side = self._list_sides(pair)
        return self._is_full(label_side, label) and self._is_full(text_side, text)

    def _is_full(self, side: Side, after: Text) -> bool:
        before = side.lines[-1]
        if " " in before.text or not self._is_rest(side, after):
            return False
        space = side.limit - before.right
        return space < self._frame.scale(LETTER)


def find_start(lines: Sequence[Text], labels: Iterable[Label]) -> float | None:
    """Finds the left edge of the texts beside the labels, in the first line that starts with one of these labels."""
    known = tuple(labels)
    for line in lines:
        found = filter(None, map(line.find_words, known))
        ends = [words.right for words in found if words.left == line.left]
        text = line.within(left=ends[0]) if ends else None
        if text:
            return text.left
    return None
