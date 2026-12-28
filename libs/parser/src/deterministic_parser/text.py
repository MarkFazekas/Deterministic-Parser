"""The text of a page as a schema sees it: in reading order, with word gaps and lines taken from the coordinates."""

import re
from functools import cached_property
from typing import TYPE_CHECKING
from unicodedata import normalize

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from deterministic_parser.extraction import CharacterTable
    from deterministic_parser.label import Label

# In units of the font size.
SAME_LINE = 0.4
WORD_GAP = 0.15
CELL_GAP = 1.0


class SchemaError(Exception):
    """A schema did something that is not allowed, or relied on something that the document does not have."""


class Text:
    """Some characters of one page, in reading order; it is false when it has none.

    It never changes. Every way of narrowing it down returns another text, and nothing is claimed by looking at it.
    Edges are in points from the top left corner of the page.
    """

    def __init__(self, layout: PageLayout, indexes: Sequence[int]) -> None:
        """Is called by the engine only; a schema gets its texts from `document.pages`."""
        self._layout = layout
        self.indexes = indexes

    def __bool__(self) -> bool:
        """Tells whether there is any character."""
        return bool(self.indexes)

    def __str__(self) -> str:
        """Returns the text."""
        return self.text

    @property
    def page(self) -> int:
        """The number of the page, counted from 1."""
        return self._layout.page_number

    @cached_property
    def text(self) -> str:
        """The characters as they are in the PDF, with a space between words and a line break between lines."""
        return self._layout.join(self.indexes, self._layout.characters.texts)

    @property
    def left(self) -> float:
        """The left edge."""
        return min(self._pick(self._layout.characters.left))

    @property
    def top(self) -> float:
        """The top edge."""
        return min(self._pick(self._layout.characters.top))

    @property
    def right(self) -> float:
        """The right edge."""
        return max(self._pick(self._layout.characters.right))

    @property
    def bottom(self) -> float:
        """The bottom edge."""
        return max(self._pick(self._layout.characters.bottom))

    @property
    def size(self) -> float:
        """The largest font size."""
        return max(self._pick(self._layout.characters.size))

    @property
    def lines(self) -> tuple[Text, ...]:
        """The lines from top to bottom; text at another angle comes last."""
        return self._split(self._layout.is_new_line)

    @property
    def cells(self) -> tuple[Text, ...]:
        """The parts of the lines that lie clearly apart, such as the cells of a table row."""
        return self._split(self._layout.is_new_cell)

    def within(
        self,
        *,
        left: float = float("-inf"),
        top: float = float("-inf"),
        right: float = float("inf"),
        bottom: float = float("inf"),
    ) -> Text:
        """Keeps the characters whose centre is between the edges."""
        characters = self._layout.characters
        kept = [
            index
            for index in self.indexes
            if left <= (characters.left[index] + characters.right[index]) / 2 < right
            and top <= (characters.top[index] + characters.bottom[index]) / 2 < bottom
        ]
        return Text(self._layout, kept)

    def find(self, wording: str | Label) -> Text | None:
        """Finds the first place, in reading order, with these whole words, or with any wording of the label.

        Ligatures and other compatible forms equal their letters, and gaps and line breaks do not matter.
        """
        wordings = (wording,) if isinstance(wording, str) else wording.wordings
        places = [place for one in wordings if (place := self._find_words(squash(one)))]
        # Of two wordings at the same place, such as "Total" and "Total due", the longer one counts.
        first = min(places, key=lambda place: (place.start, -place.stop), default=None)
        return self._take(first.start, first.stop) if first else None

    def search(self, pattern: str) -> Text | None:
        """Finds the first match of a regular expression in the text, in which ligatures equal their letters."""
        match = re.search(pattern, self._searchable)
        if match is None or not match.group().strip():
            return None
        owners = self._owners(self._searchable_parts)
        # A gap belongs to the character before it.
        start = match.start() + len(match.group()) - len(match.group().lstrip())
        return self._take(owners[start], owners[match.end() - 1] + 1)

    @cached_property
    def _squashed_parts(self) -> list[str]:
        texts = self._layout.characters.texts
        return [squash(texts[index]) for index in self.indexes]

    @cached_property
    def _squashed(self) -> str:
        return "".join(self._squashed_parts)

    @cached_property
    def _searchable_parts(self) -> list[str]:
        texts = self._layout.characters.texts
        return self._layout.add_gaps(self.indexes, [normalize("NFKC", texts[index]) for index in self.indexes])

    @cached_property
    def _searchable(self) -> str:
        return "".join(self._searchable_parts)

    def _owners(self, parts: list[str]) -> list[int]:
        return [position for position, part in enumerate(parts) for _ in part]

    def _find_words(self, words: str) -> range | None:
        """Returns the positions of the first match that neither starts nor ends inside a word."""
        start = self._squashed.find(words) if words else -1
        if start < 0:
            return None
        owners = self._owners(self._squashed_parts)
        while start >= 0:
            end = start + len(words)
            if self._is_word_edge(start, owners) and self._is_word_edge(end, owners):
                return range(owners[start], owners[end - 1] + 1)
            start = self._squashed.find(words, start + 1)
        return None

    def _is_word_edge(self, position: int, owners: list[int]) -> bool:
        if position in {0, len(owners)}:
            return True
        before, after = owners[position - 1], owners[position]
        if before == after:
            return False
        is_inside = self._squashed[position - 1].isalnum() and self._squashed[position].isalnum()
        return not is_inside or bool(self._layout.find_gap(self.indexes[before], self.indexes[after]))

    def _take(self, start: int, end: int) -> Text:
        return Text(self._layout, self.indexes[start:end])

    def _pick(self, numbers: Sequence[float]) -> Iterable[float]:
        if not self.indexes:
            message = "The schema asked for an edge or the size of a text that has no characters"
            raise SchemaError(message)
        return (numbers[index] for index in self.indexes)

    def _split(self, is_new: Callable[[int, int], bool]) -> tuple[Text, ...]:
        starts = [
            position
            for position in range(1, len(self.indexes))
            if is_new(self.indexes[position - 1], self.indexes[position])
        ]
        if not self.indexes:
            return ()
        ends = [*starts, len(self.indexes)]
        return tuple(self._take(start, end) for start, end in zip([0, *starts], ends, strict=True))


class PageLayout:
    """The characters of a page in reading order."""

    def __init__(self, page_number: int, characters: CharacterTable) -> None:
        """Finds the lines."""
        self.page_number = page_number
        self._lines: list[int] = []
        self.characters = characters.select(self._sort(characters))

    def select_all(self) -> Text:
        """Returns the text of the whole page."""
        return Text(self, range(len(self.characters)))

    def is_new_line(self, before: int, after: int) -> bool:
        """Tells whether two characters are on different lines."""
        return self._lines[before] != self._lines[after]

    def is_new_cell(self, before: int, after: int) -> bool:
        """Tells whether two characters lie clearly apart."""
        return self.is_new_line(before, after) or self._measure_gap(before, after) > CELL_GAP

    def find_gap(self, before: int, after: int) -> str:
        """Returns what separates two characters: a line break, a space or nothing."""
        if self.is_new_line(before, after):
            return "\n"
        return " " if self._measure_gap(before, after) > WORD_GAP else ""

    def add_gaps(self, indexes: Sequence[int], parts: Sequence[str]) -> list[str]:
        """Adds to the text of each character the gap that follows it."""
        gaps = [self.find_gap(indexes[place - 1], indexes[place]) for place in range(1, len(indexes))]
        return [part + gap for part, gap in zip(parts, [*gaps, ""], strict=True)] if parts else []

    def join(self, indexes: Sequence[int], texts: Sequence[str]) -> str:
        """Writes characters as one text."""
        return "".join(self.add_gaps(indexes, [texts[index] for index in indexes]))

    def _measure_gap(self, before: int, after: int) -> float:
        characters = self.characters
        size = max(characters.size[before], characters.size[after])
        return (characters.start[after] - characters.end[before]) / size if size else 0

    def _sort(self, characters: CharacterTable) -> list[int]:
        """Puts characters with nearly the same baseline on one line, and each line in order."""
        angle, baseline, size = characters.angle, characters.baseline, characters.size
        order: list[tuple[int, float, int]] = []
        first = None
        line = -1
        for index in sorted(range(len(characters)), key=lambda one: (angle[one], baseline[one])):
            if first is None or angle[index] != angle[first] or baseline[index] - baseline[first] > SAME_LINE * size[index]:
                first = index
                line += 1
            order.append((line, characters.start[index], index))
        order.sort()
        self._lines = [place[0] for place in order]
        return [place[2] for place in order]


def squash(wording: str) -> str:
    """Leaves out what does not count when wordings are compared: gaps, and the difference between equal forms.

    NFKD gives the same answer as NFKC, but does not depend on how a letter and its accent are split.
    """
    return "".join(normalize("NFKD", wording).split())
