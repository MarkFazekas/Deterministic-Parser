"""Finds the items in the table, which may continue on the next pages below a repeated header."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.wise_classic.v0001.blocks import is_at_a_break
from deterministic_parser.schemas.invoice.wise_classic.v0001.runs import (
    find_centered,
    group_lines,
    is_centered,
    list_gaps,
    take_near,
)
from deterministic_parser.schemas.invoice.wise_classic.v0001.words import is_single, split_at_gaps

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.wise_classic.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.wise_classic.v0001.header import Header
    from deterministic_parser.schemas.invoice.wise_classic.v0001.runs import Run

UNIT_COST = "unit_cost"
QUANTITY = "quantity"
AMOUNT = "amount"
NUMBERS = (UNIT_COST, QUANTITY, AMOUNT)
# In units of the usual font size, from the top of the page: where the first text below a repeated header starts.
BELOW_HEADER = 12
# The space that a full line leaves: that between two columns, and less than one more digit.
FULL_LINE = 1


class Item(NamedTuple):
    """The texts of an item, which has a run of lines for each of its numbers."""

    description: list[Text]
    numbers: Mapping[str, Run]


class PageRuns(NamedTuple):
    """The texts of the table on one page, by column."""

    descriptions: Sequence[Run]
    numbers: Mapping[str, Sequence[Run]]


class Broken(NamedTuple):
    """An item that is taller than its page, with the lines of its description so far."""

    item: Item
    lines: list[Text]


class Table:
    """The columns of the table."""

    def __init__(self, frame: Frame, header: Header) -> None:
        """Takes the first header."""
        self._frame = frame
        self._left = header.left
        self._rights = header.rights
        # Where the space of each number starts: right of the column before it.
        self._starts = (header.labels[0].right, *header.rights)

    def find_items(self, pages: Iterable[Sequence[Text]]) -> list[Item]:
        """Finds the items in the lines below the header of each page."""
        found: list[Item] = []
        broken: Broken | None = None
        for lines in pages:
            runs = self._find_runs(lines)
            items, start = self._match(runs)
            if broken:
                broken = self._continue(broken, runs.descriptions[:start])
            if items:
                broken = self._find_broken(items[-1], runs.descriptions)
            found.extend(items)
        return found

    def _find_runs(self, lines: Sequence[Text]) -> PageRuns:
        rows = [self._split(line) for line in lines]
        descriptions = [row[0] for row in rows]
        texts = self._frame.take_aligned(descriptions, self._left)
        numbers = {}
        for column, name in enumerate(NUMBERS):
            cells = filter(None, (row[column + 1] for row in rows))
            numbers[name] = self._find_numbers(cells, column)
        return PageRuns(group_lines(self._frame, texts), numbers)

    def _split(self, line: Text) -> tuple[Text, ...]:
        """Splits a line into the description and the numbers.

        Two columns can be so near to each other that they look like one text. They are only separated at the edge at
        which a column is aligned, and only if the gap there is wider than that between two words.
        """
        unit_cost_right, quantity_right, _ = self._rights
        _, row = self._frame.cut_before(line, self._left)
        row, amount = self._frame.cut_after(row, quantity_right)
        row, quantity = self._frame.cut_after(row, unit_cost_right)
        description = split_at_gaps(row)
        unit_cost = []
        if description and self._frame.is_same(description[-1].right, unit_cost_right):
            unit_cost.append(description.pop())
        return row.pick(description), row.pick(unit_cost), quantity, amount

    def _find_numbers(self, cells: Iterable[Text], column: int) -> list[Run]:
        """Finds the numbers of a column. One only goes on in the next line if its line has no more space."""
        right = self._rights[column]
        aligned = [cell for cell in cells if self._frame.is_same(cell.right, right)]
        runs = group_lines(self._frame, list(filter(is_single, aligned)))
        # Up to here a full line reaches to the left.
        end = self._starts[column] + FULL_LINE * self._frame.unit
        return [run for run in runs if run.has_full_lines(end)]

    def _match(self, runs: PageRuns) -> tuple[list[Item], int]:
        """Finds the items of a page, and the place of the first description that belongs to one of them.

        The layout prints all three numbers of every item, so a lone number is not one. All texts of an item have the
        same middle.
        """
        found = []
        used: set[int] = set()
        beside = [self._list_numbers(runs, amount) for amount in runs.numbers[AMOUNT]]
        rows = [numbers for numbers in beside if len(numbers) == len(NUMBERS)]
        gaps = list_gaps(self._frame, [numbers[AMOUNT] for numbers in rows])
        for numbers, gap in zip(rows, gaps, strict=True):
            places = find_centered(self._frame, runs.descriptions, gap)
            # If two items could have the same text, nobody can tell whose it is.
            free = places if used.isdisjoint(places) else ()
            used.update(places)
            texts = [line for place in free for line in runs.descriptions[place].lines]
            found.append(Item(texts, numbers))
        return found, min(used, default=len(runs.descriptions))

    def _list_numbers(self, runs: PageRuns, amount: Run) -> dict[str, Run]:
        numbers = {}
        for name in NUMBERS:
            for run in runs.numbers[name]:
                if is_centered(self._frame, run, amount.center):
                    numbers[name] = run
        return numbers

    def _find_broken(self, item: Item, descriptions: Sequence[Run]) -> Broken | None:
        """Tells whether the last item of a page is broken: its numbers are beside its first line, not its middle."""
        top = item.numbers[AMOUNT].top
        for place, run in enumerate(descriptions):
            if self._frame.is_same(run.top, top) and not item.description:
                return Broken(item, take_near(self._frame, descriptions[place:]))
        return None

    def _continue(self, broken: Broken, above: Sequence[Run]) -> Broken | None:
        """Adds the lines above the first item of a page to a broken item, and returns it if they do continue it."""
        lines = take_near(self._frame, above)
        if not lines:
            return None
        last, first = broken.lines[-1], lines[0]
        is_at_top = first.top <= BELOW_HEADER * self._frame.unit
        if not is_at_top or not is_at_a_break(self._frame, last, first):
            return None
        broken.lines.extend(lines)
        broken.item.description.clear()
        broken.item.description.extend(broken.lines)
        return broken
