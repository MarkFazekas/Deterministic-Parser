"""The part of the graphics state that decides whether text can be seen, which pdfminer.six does not follow."""

from itertools import batched
from math import hypot, inf
from typing import TYPE_CHECKING, Any, NamedTuple

from pdfminer import pdfinterp
from pdfminer.pdffont import PDFType3Font
from pdfminer.pdftypes import dict_value, resolve1
from pdfminer.utils import apply_matrix_pt

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from pdfminer.pdffont import PDFFont
    from pdfminer.utils import Matrix, Point, Rect

# A command that builds a path, and its numbers.
type PathPart = tuple[Any, ...]

FILLING_MODES = frozenset((0, 2, 4, 6))
STROKING_MODES = frozenset((1, 2, 5, 6))
INVISIBLE_MODE = 3
CLIP_MODE = 7
RECTANGLE = "mlllh"
NO_LIMIT = (-inf, -inf, inf, inf)


class Clip(NamedTuple):
    """The area outside which nothing is drawn."""

    # Never smaller than the real area; empty if there is no limit.
    limit: Rect | None = None
    # The real area may be smaller than the limit.
    is_rough: bool = False

    def cut(self, path: Sequence[PathPart], matrix: Matrix) -> Clip:
        """Returns what is left inside a path."""
        points = [apply_matrix_pt(matrix, point) for point in _list_points(path)]
        # Viewers do not agree on a path without a line.
        if len(points) < 2:  # noqa: PLR2004 -- a line has two ends
            return self
        across, up = zip(*points, strict=True)
        left, bottom, right, top = self.limit or NO_LIMIT
        limit = (
            max(left, min(across)),
            max(bottom, min(up)),
            min(right, max(across)),
            min(top, max(up)),
        )
        commands = "".join([part[0] for part in path])
        is_rectangle = commands == RECTANGLE and _is_upright(across, up)
        return Clip(limit, is_rough=self.is_rough or not is_rectangle)


def outline(left: float, bottom: float, right: float, top: float) -> list[PathPart]:
    """Returns the path of a rectangle."""
    lower = [("m", left, bottom), ("l", right, bottom)]
    upper = [("l", right, top), ("l", left, top)]
    return [*lower, *upper, ("h",)]


def _list_points(path: Sequence[PathPart]) -> Iterator[Point]:
    for _, *numbers in path:
        yield from batched(numbers, 2, strict=True)


def _is_upright(across: Sequence[float], up: Sequence[float]) -> bool:
    """Tells whether the corners of a rectangle lie at only two places in each direction."""
    places = set(across), set(up)
    return max(map(len, places)) <= 2  # noqa: PLR2004 -- see above


class GraphicState(pdfinterp.PDFGraphicState):
    """Adds the transparency and the clip."""

    def __init__(self) -> None:
        """Starts without any of them."""
        super().__init__()
        self.fill_alpha: float = 1
        self.stroke_alpha: float = 1
        # As the commands state it; the scale of the page is not in it.
        self.line_width: float = 1
        self.is_masked = False
        self._clip = Clip()
        self._next_path: Sequence[PathPart] = ()
        self._next_matrix: Matrix = (1, 0, 0, 1, 0, 0)

    @property
    def clip(self) -> Clip:
        """The area that can be drawn on."""
        if self._next_path:
            self._clip = self._clip.cut(self._next_path, self._next_matrix)
            self._next_path = ()
        return self._clip

    def add_clip(self, path: Sequence[PathPart], matrix: Matrix) -> None:
        """Limits the area to a path, which may still grow until the next drawing command."""
        self._clip = self.clip
        self._next_path = path
        self._next_matrix = matrix

    def roughen_clip(self) -> None:
        """Notes that text is a part of the clip."""
        self._clip = self.clip._replace(is_rough=True)

    def change_transparency(self, entries: dict[str, Any]) -> None:
        """Takes over the entries of a graphics state that has some."""
        fill_alpha = resolve1(entries.get("ca"))
        if isinstance(fill_alpha, int | float):
            self.fill_alpha = fill_alpha
        stroke_alpha = resolve1(entries.get("CA"))
        if isinstance(stroke_alpha, int | float):
            self.stroke_alpha = stroke_alpha
        mask = resolve1(entries.get("SMask"))
        if mask is not None:
            # The name None ends a mask.
            self.is_masked = isinstance(mask, dict)

    def is_transparent(self, render_mode: int) -> bool:
        """Tells whether text in a render mode is drawn, but fully transparent."""
        if min(self.fill_alpha, self.stroke_alpha) > 0:
            return False
        alphas = []
        if render_mode in FILLING_MODES:
            alphas.append(self.fill_alpha)
        if render_mode in STROKING_MODES:
            alphas.append(self.stroke_alpha)
        return bool(alphas) and max(alphas) <= 0

    def copy(self) -> GraphicState:
        """Copies everything."""
        # So that not every copy has to do it again.
        self._clip = self.clip
        twin = GraphicState.__new__(GraphicState)
        # None of the entries is ever changed in place.
        twin.__dict__.update(self.__dict__)
        return twin


class Type3Font(PDFType3Font):
    """A font that draws its characters with commands."""

    def __init__(self, manager: pdfinterp.PDFResourceManager, spec: Mapping[str, Any]) -> None:
        """Reads the font."""
        super().__init__(manager, spec)
        # Without resources of its own it uses those of the page.
        resources = dict_value(spec.get("Resources", {"ExtGState": None}))
        self.may_change_transparency = "ExtGState" in resources


def is_transparent(font: PDFFont | None, state: GraphicState, render_mode: int) -> bool:
    """Tells whether text is so transparent that nobody can see it."""
    if not isinstance(font, Type3Font):
        return state.is_transparent(render_mode)
    # Its characters may be filled and stroked, whatever the render mode is.
    return max(state.fill_alpha, state.stroke_alpha) <= 0 and not font.may_change_transparency


def find_scale(matrix: Matrix) -> float:
    """Returns by how much a matrix enlarges, in the direction in which it enlarges more."""
    axes = matrix[:2], matrix[2:4]
    return max(hypot(*axis) for axis in axes)


def measure_glyphs(font: PDFType3Font) -> float:
    """Returns how large the letters of a font are at the size 1; unlike other fonts it may have any scale."""
    height: float = abs(font.get_height())
    if height:
        return height
    # Many fonts state an empty box. Letters are about as high as the widest of them is wide.
    widest: float = max(font.widths.values(), default=0)
    return abs(widest * font.hscale) or 1


# pdfminer.six has no other way to replace it.
pdfinterp.PDFType3Font = Type3Font  # type: ignore[attr-defined,assignment]
