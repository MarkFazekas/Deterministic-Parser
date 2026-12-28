"""Compares the outlines of letters, so that a letter can be recognised by what its font draws."""

import json
from functools import cache
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple
from unicodedata import normalize

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence
    from fractions import Fraction

# The script `collect_outlines.py` writes it.
DATA_FILE = Path(__file__).with_name("known_outlines.json")
# In bytes, so many that two outlines never have the same value by chance.
DIGEST_LENGTH = 16
# The soft hyphen, the hyphen of Unicode and the one that does not break: all of them are the same sign as the usual
# hyphen, and only the rule for the end of a line differs. The minus sign and the dashes are other signs.
HYPHENS = str.maketrans(dict.fromkeys("\N{SOFT HYPHEN}\N{HYPHEN}\N{NON-BREAKING HYPHEN}", "-"))


class Point(NamedTuple):
    """A point of an outline, in units of the font size."""

    across: Fraction
    up: Fraction
    # The outline runs through some points, and the others only bend it.
    is_on_line: bool

    def __str__(self) -> str:
        """Describes the point for the digest."""
        return f"{self.across},{self.up},{self.is_on_line:d}"

    def find_middle(self, other: Point) -> Point:
        """Returns the point in the middle of two that bend the outline, through which it always runs."""
        across = self.across + other.across
        up = self.up + other.up
        return Point(across / 2, up / 2, is_on_line=True)


type Contour = Sequence[Point]


def unify(letter: str) -> str:
    """Returns one value for signs that are the same in every way that matters for data."""
    return normalize("NFC", letter).translate(HYPHENS)


def digest(contours: Iterable[Contour]) -> str | None:
    """Returns a short value that only equal outlines have, or nothing if there is no outline.

    The place of an outline counts, so a full stop is not a dot in the middle of the line. It does not count where a
    contour starts, which contour comes first, and whether a point is stated that follows from its neighbours.
    """
    described = sorted(map(_describe, contours))
    if not described:
        return None
    text = "\n".join(described)
    # As a number, because the letters in a hexadecimal one can look like a word.
    whole = sha256(text.encode()).digest()
    return str(int.from_bytes(whole[:DIGEST_LENGTH]))


def find_drawn_letters(outline: str | None) -> str:
    """Returns every letter that has this outline in a known font: none, one, or several that look alike."""
    return _read_known().get(outline or "", "")


@cache
def _read_known() -> Mapping[str, str]:
    known: dict[str, str] = {}
    for font in json.loads(DATA_FILE.read_text("utf-8")):
        for letters, outlines in font["outlines"].items():
            for outline in outlines.split():
                together = set(known.get(outline, "") + letters)
                known[outline] = "".join(sorted(together))
    return known


def _describe(contour: Contour) -> str:
    points = list(_complete(contour))
    start = points.index(min(points))
    turned = points[start:] + points[:start]
    return " ".join(map(str, turned))


def _complete(contour: Contour) -> Iterator[Point]:
    """Adds the points that TrueType leaves out."""
    for point, after in pairwise((*contour, contour[0])):
        yield point
        if not (point.is_on_line or after.is_on_line):
            yield point.find_middle(after)
