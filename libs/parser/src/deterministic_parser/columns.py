"""Finds the columns of a table."""

from typing import TYPE_CHECKING

from deterministic_parser.text import SchemaError

if TYPE_CHECKING:
    from deterministic_parser.text import Text

# In units of the font size.
SAME_EDGE = 0.5


class Columns:
    """The columns of a table, which are known by the edges of their headers."""

    def __init__(self, header: Text, *names: str) -> None:
        """Takes the line with the headers, and a name for each of them from left to right."""
        cells = header.cells
        if len(cells) != len(names):
            message = f"The header of the table has {len(cells)} cells instead of {len(names)}"
            raise SchemaError(message)
        self._headers = dict(zip(names, cells, strict=True))

    def split(self, lines: Text) -> dict[str, Text]:
        """Returns the text of each column in one or more lines; it is empty where the column has nothing.

        A cell belongs to the column whose header has the same left edge or the same right edge, if it does not reach
        below another header: values that nearly touch look like one cell. Any other cell is in no column, so that it
        becomes a leftover instead of a guess. So is one that `Text.is_single` tells to be more than one text.
        """
        found: dict[str, list[Text]] = {name: [] for name in self._headers}
        for cell in lines.cells:
            name = self._find_column(cell)
            if name is not None:
                found[name].append(cell)
        return {name: lines.pick(cells) for name, cells in found.items()}

    def _find_column(self, cell: Text) -> str | None:
        headers = self._headers.items()
        below = [column for column in headers if _is_below(cell, column[1])]
        if len(below) != 1 or not cell.is_single:
            return None
        name, header = below[0]
        return name if _is_aligned(cell, header) else None


def _is_below(cell: Text, header: Text) -> bool:
    return cell.left < header.right and cell.right > header.left


def _is_aligned(cell: Text, header: Text) -> bool:
    from_left = abs(cell.left - header.left)
    from_right = abs(cell.right - header.right)
    return min(from_left, from_right) <= SAME_EDGE * header.size
