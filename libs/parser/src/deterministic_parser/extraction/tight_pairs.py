"""Finds letters that are set so tightly that their widths overlap, although their ink does not, such as "r.".

The box of the ink does not tell, because the dot lies under the arm of the "r", and so inside its box. So a picture
must show a plain margin all around the ink of one of the two letters, with the other letter outside.
"""

from dataclasses import replace
from itertools import pairwise
from typing import TYPE_CHECKING

from deterministic_parser.crowding import CLEAR_OVERLAP

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.extraction.geometry import Area
    from deterministic_parser.extraction.pdfium import PageOpinion
    from deterministic_parser.extraction.visibility import DrawnCharacter

# In pixels for the font size, so that small letters can be told apart as well as large ones.
RESOLUTION = 200
# In units of the font size: where the margin starts and ends. The edge of the ink itself is blurred in the picture.
INNER_MARGIN = 0.012
OUTER_MARGIN = 0.022
# Each kind of pair takes a picture. Far more than there are on a page of normal text.
MAX_KINDS = 40
# The font, both letters and the distance between them.
type Kind = tuple[str, str, str, float]


def separate_tight_pairs(drawn: list[DrawnCharacter], opinion: PageOpinion) -> None:
    """Lets a letter end where the next one starts, if they are certainly not printed over each other."""
    known: dict[Kind, bool] = {}
    for index, (before, after) in enumerate(pairwise(drawn)):
        if not _is_tight(before, after):
            continue
        kind = _describe(before, after)
        if kind not in known:
            has_room = len(known) < MAX_KINDS
            known[kind] = has_room and _are_apart(before, after, opinion)
        if known[kind]:
            shortened = before.character._replace(end=after.character.start)
            drawn[index] = replace(before, character=shortened)


def _is_tight(before: DrawnCharacter, after: DrawnCharacter) -> bool:
    """Tells whether a letter starts over the one that was drawn before it, on the same line and in the same font."""
    start = after.character.start
    allowed = CLEAR_OVERLAP * after.character.em
    # Nearly all letters start after the one before them.
    if not before.character.start < start < before.character.end - allowed:
        return False
    one, other = before.letter, after.letter
    is_same_line = one.angle == other.angle and one.is_level_with(other)
    return is_same_line and one.looks_like(other)


def _describe(before: DrawnCharacter, after: DrawnCharacter) -> Kind:
    one, other = before.letter, after.letter
    distance = after.character.start - before.character.start
    share = round(distance / after.character.em, 2)
    return one.font, one.text, other.text, share


def _are_apart(before: DrawnCharacter, after: DrawnCharacter, opinion: PageOpinion) -> bool:
    first, second = opinion.find_ink(before), opinion.find_ink(after)
    size = after.character.size
    if first is None or second is None or not size:
        return False
    judge = _MarginJudge(size, opinion)
    return judge.is_alone(first, second) or judge.is_alone(second, first)


class _MarginJudge:
    def __init__(self, size: float, opinion: PageOpinion) -> None:
        self._size = size
        self._opinion = opinion

    def is_alone(self, ink: Area, other: Area) -> bool:
        """Tells whether there is a plain margin around the ink of a letter, and the other letter is not inside."""
        inner = ink.widen(INNER_MARGIN * self._size)
        outer = ink.widen(OUTER_MARGIN * self._size)
        if outer.contains(other):
            return False
        picture = self._opinion.draw_part(outer, RESOLUTION / self._size)
        if picture is None:
            return False
        colours = set(map(picture.find_single_colour, _list_sides(inner, outer)))
        return len(colours) == 1 and None not in colours


def _list_sides(inner: Area, outer: Area) -> Sequence[Area]:
    """Returns the four sides of a frame."""
    return (
        outer._replace(bottom=inner.top),
        outer._replace(top=inner.bottom),
        outer._replace(right=inner.left),
        outer._replace(left=inner.right),
    )
