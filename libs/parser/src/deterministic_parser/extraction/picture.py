"""A page as an image, which shows whether a letter leaves a trace."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.extraction.geometry import Area

Colour = tuple[int, ...]

CHANNELS = 3


@dataclass(frozen=True, slots=True)
class Picture:
    """A page as an image."""

    width: int
    height: int
    scale: float
    pixels: bytes

    def find_single_colour(self, place: Area) -> Colour | None:
        """Returns the colour at a place, if it is the same everywhere."""
        rows = list(self._cut_rows(place))
        if not rows or not rows[0]:
            return None
        colour = rows[0][:CHANNELS]
        plain = colour * (len(rows[0]) // CHANNELS)
        # Nearly every letter crosses the middle, so for most of them one row is enough.
        middle = rows[len(rows) // 2]
        if middle == plain and set(rows) == {plain}:
            return tuple(colour)
        return None

    def _cut_rows(self, place: Area) -> Iterator[bytes]:
        left, right = self._to_pixels(place.left, place.right, self.width)
        top, bottom = self._to_pixels(place.top, place.bottom, self.height)
        stride = self.width * CHANNELS
        length = max(0, right - left) * CHANNELS
        for row in range(top, bottom):
            start = row * stride + left * CHANNELS
            yield self.pixels[start : start + length]

    def _to_pixels(self, start: float, end: float, limit: int) -> tuple[int, int]:
        first = max(0, round(start * self.scale))
        last = max(first + 1, round(end * self.scale))
        return first, min(limit, last)
