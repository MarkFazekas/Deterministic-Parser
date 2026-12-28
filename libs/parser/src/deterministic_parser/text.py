"""The text of a page as a schema sees it."""

from functools import cached_property
from math import inf
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.cutting import cut_line
from deterministic_parser.result import Box
from deterministic_parser.wording import WordSearch, search_pattern, split_where

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.label import Label
    from deterministic_parser.layout import PageLayout


# In units of the font size.
EDGE_TOLERANCE = 0.1
# Where a line is cut, beside the edge at which a column is aligned.
CUT_DISTANCE = 0.2


class SchemaError(Exception):
    """A schema did something that is not allowed, or relied on something that the document does not have."""


class Labelled(NamedTuple):
    """A line that starts with a known label."""

    label: Label
    # The label as it is printed.
    wording: Text
    # What stands behind the label; it is empty if nothing does, and missing if it is not certain that it is one value.
    rest: Text | None


class Text:  # noqa: WPS214 -- it is the one thing that the author of a schema has to know
    """Some characters of one page, in reading order; it is false when it has none.

    It never changes. Every way of narrowing it down returns another text, and nothing is claimed by looking at it.
    Edges are in points from the top left corner of the page.
    """

    def __init__(self, layout: PageLayout, indexes: Sequence[int]) -> None:
        """Is called by the engine only; a schema gets its texts from `document.pages`."""
        self.indexes = indexes
        self._layout = layout

    def __bool__(self) -> bool:
        """Tells whether there is any character."""
        return bool(self.indexes)

    def __str__(self) -> str:
        """Returns the text."""
        return self.text

    def __eq__(self, other: object) -> bool:
        """Tells whether two texts are the same characters of the document; the same words elsewhere are not equal."""
        if not isinstance(other, Text):
            return NotImplemented
        return self._place == other._place

    def __hash__(self) -> int:
        """Fits the comparison."""
        return hash(self._place)

    @property
    def page(self) -> int:
        """The number of the page, counted from 1."""
        return self._layout.page_number

    @cached_property
    def text(self) -> str:
        """The characters as they are in the PDF, with a space between words and a line break between lines."""
        return "".join(self._parts)

    @property
    def left(self) -> float:
        """The left edge."""
        return min(self._measure(self._layout.characters.left))

    @property
    def top(self) -> float:
        """The top edge."""
        return min(self._measure(self._layout.characters.top))

    @property
    def right(self) -> float:
        """The right edge."""
        return max(self._measure(self._layout.characters.right))

    @property
    def bottom(self) -> float:
        """The bottom edge."""
        return max(self._measure(self._layout.characters.bottom))

    @property
    def box(self) -> Box:
        """All four edges."""
        return Box(
            left=self.left,
            top=self.top,
            right=self.right,
            bottom=self.bottom,
        )

    @property
    def size(self) -> float:
        """The largest font size; it is corrected if the letters are drawn much smaller or larger than the PDF states.

        Smaller letters among the others do not change it; `is_single` notices them.
        """
        return max(self._measure(self._layout.characters.size))

    @property
    def is_single(self) -> bool:
        """Tells whether nothing shows that this is more than one text.

        It is on one line without a wide gap, and all its letters have the same size and stand at the same height. Small
        print in the gap between two words is therefore noticed, and so is a raised letter.
        """
        has_one_cell = len(self.cells) == 1
        return has_one_cell and self._layout.is_even(self.indexes)

    @cached_property
    def lines(self) -> tuple[Text, ...]:
        """The lines from top to bottom; text at another angle comes last."""
        runs = split_where(self._layout.is_new_line, self.indexes)
        return tuple(map(self._take, runs))

    @cached_property
    def cells(self) -> tuple[Text, ...]:
        """The parts of the lines that lie clearly apart, such as the cells of a table row."""
        runs = split_where(self._layout.is_new_cell, self.indexes)
        return tuple(map(self._take, runs))

    def within(
        self,
        *,
        left: float = -inf,
        top: float = -inf,
        right: float = inf,
        bottom: float = inf,
    ) -> Text:
        """Keeps the characters whose centre is between the edges."""
        characters = self._layout.characters
        kept = []
        for index in self.indexes:
            across = _find_middle(characters.left[index], characters.right[index])
            down = _find_middle(characters.top[index], characters.bottom[index])
            if left <= across < right and top <= down < bottom:
                kept.append(index)
        return Text(self._layout, kept)

    def take_column(self, *, left: float = -inf, right: float = inf) -> Text:
        """Keeps the cells that lie completely between the edges of a column.

        A cell that crosses an edge is in no column, because it may be one text that is too long, or two that touch.
        """
        kept = []
        for cell in self.cells:
            tolerance = EDGE_TOLERANCE * cell.size
            starts_inside = cell.left >= left - tolerance
            if starts_inside and cell.right <= right + tolerance:
                kept.append(cell)
        return self.pick(kept)

    def take_column_lines(self, *, left: float = -inf, right: float = inf) -> tuple[Text, ...]:
        """Returns the lines of a column that have a single text in it, as `is_single` tells.

        If there are two on one line, nobody can tell which of them belongs to the column. So the line is left out,
        instead of joining them to one value.
        """
        lines = self.take_column(left=left, right=right).lines
        return tuple(line for line in lines if line.is_single)

    def cut_before(self, edge: float) -> tuple[Text, Text]:
        """Cuts each line before the left edge of a column, and returns what is left and what is right of the cut.

        It is for columns that come so near to each other that their texts are one cell. The gap at the cut must still
        be wider than that between two words. Otherwise a text crosses the edge, and its line is in neither part.
        """
        return self._cut(edge, -CUT_DISTANCE)

    def cut_after(self, edge: float) -> tuple[Text, Text]:
        """Cuts each line after the right edge of a column, in the same way as `cut_before`."""
        return self._cut(edge, CUT_DISTANCE)

    def pick(self, parts: Iterable[Text]) -> Text:
        """Puts some parts of this text together again; parts of another page are an error."""
        wanted: set[int] = set()
        for part in parts:
            if part and part.page != self.page:
                message = f'"{part.text}" is on page {part.page} and cannot be picked from page {self.page}'
                raise SchemaError(message)
            wanted.update(part.indexes)
        kept = [index for index in self.indexes if index in wanted]
        return Text(self._layout, kept)

    def find_words(self, wording: str | Label) -> Text | None:
        """Finds the first place, in reading order, with these whole words, or with any known wording of a label.

        Ligatures and other compatible forms equal their letters, and gaps and line breaks do not matter.
        """
        wordings = (wording,) if isinstance(wording, str) else wording.wordings
        found = map(self._words.locate, wordings)
        places = [place for place in found if place]
        if not places:
            return None
        return self._take(min(places, key=_order_places))

    def split_label(self, *labels: Label) -> Labelled | None:
        """Splits a line such as "VAT ID: 17" into its label and the value, if it starts with one of the labels.

        Give it all labels that can stand on such lines. If another one follows on the same line, as in "VAT ID: 17
        Phone: 23", nobody can tell where the value ends. Then the value is missing, and so it is if `is_single` tells
        that it is more than one text. Reading a missing value stores nothing, and its characters stay leftovers.
        """
        found = filter(None, map(self._find_label, labels))
        # The longer one of two that fit, such as "Order number" and "Order".
        first = max(found, key=_measure_wording, default=None)
        if first is None or not first.rest:
            return first
        has_label = any(map(first.rest.find_words, labels))
        is_certain = first.rest.is_single and not has_label
        return first if is_certain else first._replace(rest=None)

    def search(self, pattern: str) -> Text | None:
        """Finds the first match of a regular expression in the text, in which ligatures equal their letters."""
        place = search_pattern(pattern, self._parts)
        return self._take(place) if place else None

    @cached_property
    def _place(self) -> tuple[int, tuple[int, ...]]:
        return self.page, tuple(self.indexes)

    @cached_property
    def _characters(self) -> list[str]:
        texts = self._layout.characters.texts
        return [texts[index] for index in self.indexes]

    @cached_property
    def _parts(self) -> list[str]:
        return self._layout.add_gaps(self.indexes, self._characters)

    @cached_property
    def _words(self) -> WordSearch:
        return WordSearch(self._characters, self._has_gap)

    def _find_label(self, label: Label) -> Labelled | None:
        """Finds a label at the start."""
        wording = self.find_words(label)
        if wording is None:
            return None
        length = len(wording.indexes)
        if wording != self._take(range(length)):
            return None
        rest = Text(self._layout, self.indexes[length:])
        return Labelled(label, wording, rest)

    def _cut(self, edge: float, distance: float) -> tuple[Text, Text]:
        characters = self._layout.characters
        before: list[int] = []
        after: list[int] = []
        for line in self.lines:
            left, right = cut_line(characters, line.indexes, edge, distance)
            before += left
            after += right
        return Text(self._layout, before), Text(self._layout, after)

    def _has_gap(self, before: int, after: int) -> bool:
        first = self.indexes[before]
        second = self.indexes[after]
        return bool(self._layout.find_gap(first, second))

    def _take(self, run: range) -> Text:
        return Text(self._layout, self.indexes[run.start : run.stop])

    def _measure(self, numbers: Sequence[float]) -> Iterable[float]:
        if not self.indexes:
            message = "The schema asked for an edge or the size of a text that has no characters"
            raise SchemaError(message)
        return (numbers[index] for index in self.indexes)


def _find_middle(start: float, end: float) -> float:
    return (start + end) / 2


def _measure_wording(labelled: Labelled) -> int:
    return len(labelled.wording.indexes)


def _order_places(place: range) -> tuple[int, int]:
    """Puts the longer of two wordings at the same place first, such as "Total due" before "Total"."""
    return place.start, -place.stop
