"""Recognises the QR code of the layout, which the files draw with letters.

A font shows each of the letters "A" to "P" as four modules, one above the other. So the text of the code is twelve
lines of 45 letters. It is no text that a reader can see, but only a real QR code may be left out: the letters must have
that font and stand at that place, and their modules must have the three large squares in the corners.
"""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.yettel.v0001.places import starts_at

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text

FONT = "DDBarcode"
LEFT = 494.6
TOP = 296
BOTTOM = 368
WIDTH = 45
LETTERS = f"^[A-P]{{{WIDTH}}}$"
LINES = 12
SIZE = 2.6
# From the top module to the lowest one. A letter has the bits of its light modules.
BITS = (8, 4, 2, 1)
SQUARE = (
    "#######",
    "#.....#",
    "#.###.#",
    "#.###.#",
    "#.###.#",
    "#.....#",
    "#######",
)
SQUARE_SIZE = 7
FAR = WIDTH - SQUARE_SIZE
CORNERS = ((0, 0), (0, FAR), (FAR, 0))


def claim_qr_code(document: Document) -> None:
    """Claims the letters of a QR code. Any other text at its place is a leftover."""
    lines = _find_lines(document.pages[0])
    are_parts = all(map(_is_part, lines))
    if len(lines) != LINES or not are_parts:
        return
    rows: list[str] = []
    for part in lines:
        rows.extend(_draw(part.text))
    # The code is square, and the last line has three rows more.
    is_square = "#" not in "".join(rows[WIDTH:])
    corners = {_cut_out(rows, top, left) for top, left in CORNERS}
    if is_square and corners == {SQUARE}:
        for line in lines:
            document.fixed_text(line, line.text)


def _find_lines(page: Text) -> Sequence[Text]:
    return page.within(left=LEFT - 1, top=TOP, bottom=BOTTOM).lines


def _is_part(line: Text) -> bool:
    is_font = line.fonts == {FONT} and line.size <= SIZE
    is_in_place = is_font and starts_at(line, LEFT)
    return is_in_place and line.search(LETTERS) is not None


def _draw(letters: str) -> list[str]:
    """Draws the four rows of modules of a line, a dark one as "#"."""
    numbers = [ord(letter) - ord("A") for letter in letters]
    return [_draw_row(numbers, bit) for bit in BITS]


def _draw_row(numbers: list[int], bit: int) -> str:
    return "".join("." if number & bit else "#" for number in numbers)


def _cut_out(rows: list[str], top: int, left: int) -> tuple[str, ...]:
    right = left + SQUARE_SIZE
    part = rows[top : top + SQUARE_SIZE]
    return tuple(row[left:right] for row in part)
