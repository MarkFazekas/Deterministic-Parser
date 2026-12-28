"""Extends how pdfplumber runs the drawing commands of a page, for what it does not report itself.

It keeps the render mode of a character, which says whether the character is drawn at all, and finds text in tiling
patterns, which pdfminer.six does not draw.
"""

from math import copysign, hypot
from typing import TYPE_CHECKING, Any

from pdfminer.pdfdevice import PDFTextDevice
from pdfminer.pdffont import PDFUnicodeNotDefined
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdftypes import PDFStream, dict_value, resolve1
from pdfplumber import page as pdfplumber_page

if TYPE_CHECKING:
    from pdfminer.pdffont import PDFFont
    from pdfminer.pdfpage import PDFPage
    from pdfminer.utils import Matrix

INVISIBLE_MODE = 3
TILING_PATTERN = 1
UNDECODABLE = "\N{REPLACEMENT CHARACTER}"


class _PageDevice(pdfplumber_page.PDFPageAggregatorWithMarkedContent):
    """Collects the objects of a page."""

    def __init__(self, *args: Any, **options: Any) -> None:  # noqa: ANN401 -- it passes them on
        super().__init__(*args, **options)
        self.pattern_texts: dict[object, str] = {}
        self._render_mode = 0

    def render_string(self, textstate: Any, *args: Any) -> None:  # noqa: ANN401 -- pdfminer.six defines them
        """Remembers the render mode, which pdfminer.six does not pass on to the characters."""
        self._render_mode = textstate.render
        super().render_string(textstate, *args)

    def render_char(self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, *args: Any) -> float:  # noqa: ANN401 -- pdfminer.six defines them
        """Adds to the character what a page needs to know about it."""
        advance: float = super().render_char(matrix, font, fontsize, scaling, *args)
        character: Any = self.cur_item._objs[-1]  # noqa: SLF001 -- this is where the character was added
        character.render_mode = self._render_mode
        character.font_size = abs(fontsize) * hypot(matrix[2], matrix[3])
        character.direction = copysign(1, fontsize * scaling)
        return advance

    def end_page(self, page: PDFPage) -> None:
        """Adds the texts of the patterns to the page."""
        self.cur_item.pattern_texts = tuple(self.pattern_texts.values())  # type: ignore[attr-defined]
        super().end_page(page)


class _TextCollector(PDFTextDevice):
    """Collects only the text of a drawing."""

    def __init__(self, resources: PDFResourceManager) -> None:
        super().__init__(resources)
        self.pattern_texts: dict[object, str] = {}
        self._parts: list[str] = []

    @property
    def text(self) -> str:
        """Everything that was drawn, with one space between two strings."""
        return " ".join("".join([*self._parts, *self.pattern_texts.values()]).split())

    def render_string(self, textstate: Any, *args: Any) -> None:  # noqa: ANN401 -- pdfminer.six defines them
        """Leaves out strings that are not drawn."""
        if textstate.render != INVISIBLE_MODE:
            super().render_string(textstate, *args)
            self._parts.append(" ")

    def render_char(self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, *args: Any) -> float:  # noqa: ANN401, ARG002 -- pdfminer.six defines them
        """Keeps the character."""
        cid = args[1]
        try:
            self._parts.append(font.to_unichr(cid))
        except PDFUnicodeNotDefined:
            self._parts.append(UNDECODABLE)
        return font.char_width(cid) * fontsize * scaling


class _Interpreter(PDFPageInterpreter):
    """Looks into every tiling pattern that becomes the colour."""

    device: _PageDevice | _TextCollector

    def do_SCN(self) -> None:  # noqa: N802 -- the name is the drawing command
        """Sets the colour of lines."""
        super().do_SCN()
        self._read_pattern(self.graphicstate.scolor)

    def do_scn(self) -> None:
        """Sets the colour of areas."""
        super().do_scn()
        self._read_pattern(self.graphicstate.ncolor)

    def _read_pattern(self, colour: object) -> None:
        if not isinstance(colour, str):
            return
        patterns = dict_value(self.resources.get("Pattern", {}))
        pattern = resolve1(patterns.get(colour))
        texts = self.device.pattern_texts
        if not _is_tiling(pattern) or pattern.objid in texts:
            return
        # The entry comes first, because a pattern may use itself.
        texts[pattern.objid] = ""
        texts[pattern.objid] = collect_text(self.rsrcmgr, pattern, self.resources, texts)


def _is_tiling(pattern: object) -> bool:
    return isinstance(pattern, PDFStream) and resolve1(pattern.get("PatternType")) == TILING_PATTERN


def collect_text(
    manager: PDFResourceManager,
    drawing: PDFStream,
    default_resources: dict[object, object],
    known_patterns: dict[object, str] | None = None,
) -> str:
    """Reads the text of a drawing that is not part of the content of a page, without its position."""
    collector = _TextCollector(manager)
    collector.pattern_texts.update(dict.fromkeys(known_patterns or {}, ""))
    resources = dict_value(drawing.get("Resources", {})) or default_resources
    _Interpreter(manager, collector).render_contents(resources, [drawing])
    return collector.text


# pdfplumber has no other way to replace them.
pdfplumber_page.PDFPageAggregatorWithMarkedContent = _PageDevice  # type: ignore[misc]
pdfplumber_page.PDFPageInterpreter = _Interpreter  # type: ignore[attr-defined]
