"""Finds letters that are set so tightly that their widths overlap, although their ink does not, such as "r.".

The box of the ink does not tell, because the dot lies under the arm of the "r", and so inside its box. So a picture
must show a plain margin all around the ink of the smaller letter, and a plain way from there to the outside.
"""

from dataclasses import replace
from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.crowding import CLEAR_OVERLAP

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.extraction.geometry import Area
    from deterministic_parser.extraction.pdfium import PageOpinion
    from deterministic_parser.extraction.picture import Picture
    from deterministic_parser.extraction.unnamed import FontLetters
    from deterministic_parser.extraction.visibility import DrawnCharacter

# In pixels for the font size, so that small letters can be told apart as well as large ones.
RESOLUTION = 200
# In units of the font size: where the margin starts and ends. The edge of the ink itself is blurred in the picture.
INNER_MARGIN = 0.012
OUTER_MARGIN = 0.022
# Each kind of pair takes a picture. Far more than there are on a page of normal text.
MAX_KINDS = 40
# The font and the code of both letters, and the distance between them.
type Glyph = tuple[FontLetters, int]
type Kind = tuple[Glyph, Glyph, float]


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
    """Tells whether a letter starts over the one that was drawn before it, on the same line and in the same font and colour."""
    start = after.character.start
    allowed = CLEAR_OVERLAP * after.character.em
    # Nearly all letters start after the one before them.
    if not before.character.start < start < before.character.end - allowed:
        return False
    # A colour that cannot be told may be another one.
    if before.colour is None or before.colour != after.colour:
        return False
    one, other = before.letter, after.letter
    is_same_line = one.angle == other.angle and one.is_level_with(other)
    return is_same_line and one.looks_like(other)


def _describe(before: DrawnCharacter, after: DrawnCharacter) -> Kind:
    one, other = before.letter, after.letter
    distance = after.character.start - before.character.start
    share = round(distance / after.character.em, 2)
    return (one.font_letters, one.code), (other.font_letters, other.code), share


def _are_apart(before: DrawnCharacter, after: DrawnCharacter, opinion: PageOpinion) -> bool:
    """Tells whether there is a plain margin around the smaller letter, which is open to the outside.

    The margin of the larger one proves nothing, because the other letter may cross it unseen, such as an "i" whose dot
    is above it. And a dash in the middle of an "O" has a plain margin too.
    """
    first, second = opinion.find_ink(before), opinion.find_ink(after)
    size = after.character.size
    if first is None or second is None or not size:
        return False
    small, large = sorted((first, second), key=_measure_area)
    frame = _Frame(
        inner=small.widen(INNER_MARGIN * size),
        outer=small.widen(OUTER_MARGIN * size),
        around=small.join(large).widen(OUTER_MARGIN * size),
    )
    picture = opinion.draw_part(frame.around, RESOLUTION / size)
    return picture is not None and frame.is_open(picture)


def _measure_area(ink: Area) -> float:
    return ink.width * ink.height


class _Frame(NamedTuple):
    """The margin around a letter, and the area around it and the letter beside it."""

    inner: Area
    outer: Area
    around: Area

    def is_open(self, picture: Picture) -> bool:
        """Tells whether the margin is plain, and at least one way from there to the outside as well."""
        margin = set(map(picture.find_single_colour, self._list_sides(self.outer)))
        ways_out = map(picture.find_single_colour, self._list_sides(self.around))
        is_plain = len(margin) == 1 and None not in margin
        return is_plain and not margin.isdisjoint(ways_out)

    def _list_sides(self, end: Area) -> Sequence[Area]:
        """Returns the four sides of the margin, each of them extended to an edge of a larger area."""
        above = self.outer._replace(top=end.top, bottom=self.inner.top)
        below = self.outer._replace(top=self.inner.bottom, bottom=end.bottom)
        before = self.outer._replace(left=end.left, right=self.inner.left)
        after = self.outer._replace(left=self.inner.right, right=end.right)
        return above, below, before, after
