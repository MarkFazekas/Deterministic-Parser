"""Extends how pdfplumber runs the drawing commands of a page, for what it does not report itself.

pdfminer.six leaves out text without a word: a string without a font, codes that it does not know, and tiling patterns.
All of it is noted here, so that such a page is never complete. It also forgets how a character was drawn, which says
whether anybody can see it.
"""

from dataclasses import dataclass
from math import copysign, hypot
from typing import TYPE_CHECKING, Any

from pdfminer.layout import LTRect
from pdfminer.pdfdevice import PDFTextDevice
from pdfminer.pdffont import PDFType3Font, PDFUnicodeNotDefined
from pdfminer.pdftypes import PDFStream, dict_value, resolve1
from pdfplumber import page as pdfplumber_page

from deterministic_parser.extraction.codes import count_unknown
from deterministic_parser.extraction.drawing_state import StateInterpreter
from deterministic_parser.extraction.graphics import (
    INVISIBLE_MODE,
    STROKING_MODES,
    find_scale,
    is_transparent,
)

if TYPE_CHECKING:
    from pdfminer.pdffont import PDFFont
    from pdfminer.pdfinterp import PDFResourceManager
    from pdfminer.pdfpage import PDFPage
    from pdfminer.utils import Matrix

TILING_PATTERN = 1
# In units of the font size. It is as narrow as in any font, so no word is placed beyond its real place.
WORD_SPACE = 0.2
# Whatever pdfminer.six passes on from a PDF.
Operand = Any
UNDECODABLE = "\N{REPLACEMENT CHARACTER}"


@dataclass(slots=True)
class Unread:
    """Text of a page that pdfminer.six does not return."""

    pattern_texts: tuple[str, ...] = ()
    # Codes for which there is no font, or which the font does not know.
    visible_codes: int = 0
    invisible_codes: int = 0


@dataclass(frozen=True, slots=True)
class DrawnString:
    """What all characters of a string have in common, so that it is worked out only once."""

    font: PDFFont
    is_drawing: bool
    render_mode: int
    is_unseen: bool
    outline: float
    # The font size as the command states it, which may be negative, and how far the string is raised.
    font_size: float
    rise: float
    # The same size on the page, across the line, and in the text along the line.
    stated_size: float
    stated_em: float
    direction: float
    line: int
    string: int


class _PageDevice(pdfplumber_page.PDFPageAggregatorWithMarkedContent):
    """Collects the objects of a page."""

    def __init__(self, *args: Operand, **options: Operand) -> None:
        super().__init__(*args, **options)
        self.pattern_texts: dict[object, str] = {}
        # Whether the content belongs to something that is not shown at all, such as a layer that is off.
        self.is_hidden = False
        self._unread = Unread()
        self._render_mode = 0
        self._is_unseen = False
        self._line_matrix: Matrix | None = None
        self._line = 0
        self._string = 0
        self._outline: float = 0
        self._drawn_string: DrawnString | None = None

    def note_unread(self, code_count: int, *, is_visible: bool) -> None:
        """Notes codes that will not become characters."""
        if not is_visible or self.is_hidden:
            self._unread.invisible_codes += code_count
        else:
            self._unread.visible_codes += code_count

    def render_string(self, textstate: Operand, seq: Operand, ncs: Operand, graphicstate: Operand) -> None:
        """Remembers what pdfminer.six does not pass on to the characters."""
        self._render_mode = textstate.render
        self._is_unseen = self.is_hidden or is_transparent(textstate.font, graphicstate, textstate.render)
        # Every command that starts a line sets a new matrix; strings without one between them follow each other.
        if textstate.matrix is not self._line_matrix:
            self._line_matrix = textstate.matrix
            self._line += 1
        self._string += 1
        self._outline = 0
        self._drawn_string = None
        if textstate.render in STROKING_MODES:
            self._outline = graphicstate.line_width * find_scale(self.ctm) / 2
        super().render_string(textstate, seq, ncs, graphicstate)

    def render_char(self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, *args: Operand) -> float:
        """Adds to the character what a page needs to know about it."""
        advance: float = super().render_char(matrix, font, fontsize, scaling, *args)
        character: Operand = self.cur_item._objs[-1]  # noqa: SLF001 -- this is where the character was added
        if self._drawn_string is None:
            self._drawn_string = self._describe_string(matrix, font, fontsize, scaling, args[0])
        character.drawn_string = self._drawn_string
        character.code = args[1]
        character.has_width = True
        if advance:
            return advance
        # pdfminer.six takes a width that is not stated for zero.
        widths = font.widths
        is_any_stated = any(widths.values())
        character.has_width = is_any_stated and args[1] in widths
        if is_any_stated or not character.get_text().isspace():
            return advance
        # Without this step the words of the string would have no gap between them.
        return WORD_SPACE * fontsize * scaling

    def paint_path(self, gstate: Operand, stroke: Operand, fill: Operand, evenodd: Operand, path: Operand) -> None:
        """Marks the rectangles that were drawn alone; several in one path may leave a hole."""
        if self.is_hidden:
            return
        shapes: list[Operand] = self.cur_item._objs  # noqa: SLF001 -- this is where the shapes are added
        first = len(shapes)
        # It calls itself for each part of a path with several parts.
        super().paint_path(gstate, stroke, fill, evenodd, path)
        is_alone = len(shapes) == first + 1
        for shape in shapes[first:]:
            shape.is_single_rectangle = is_alone and isinstance(shape, LTRect)

    def end_page(self, page: PDFPage) -> None:
        """Adds to the page what was not read."""
        self._unread.pattern_texts = tuple(self.pattern_texts.values())
        self.cur_item.unread = self._unread  # type: ignore[attr-defined]
        super().end_page(page)

    def _describe_string(
        self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, rise: float
    ) -> DrawnString:
        return DrawnString(
            font,
            is_drawing=isinstance(font, PDFType3Font),
            render_mode=self._render_mode,
            is_unseen=self._is_unseen,
            outline=self._outline,
            font_size=fontsize,
            rise=rise,
            stated_size=abs(fontsize) * hypot(*matrix[2:4]),
            stated_em=abs(fontsize * scaling),
            direction=copysign(1, fontsize * scaling),
            line=self._line,
            string=self._string,
        )


class _TextCollector(PDFTextDevice):
    """Collects only the text of a drawing."""

    def __init__(self, resources: PDFResourceManager) -> None:
        super().__init__(resources)
        self.pattern_texts: dict[object, str] = {}
        self.is_hidden = False
        self._parts: list[str] = []

    @property
    def text(self) -> str:
        """Everything that was drawn, with one space between two strings."""
        drawn = [*self._parts, *self.pattern_texts.values()]
        return " ".join("".join(drawn).split())

    def note_unread(self, code_count: int, *, is_visible: bool) -> None:
        """Keeps a mark for each code that will not become a character."""
        if is_visible and not self.is_hidden:
            self._parts.append(UNDECODABLE * code_count)

    def render_string(self, textstate: Operand, seq: Operand, ncs: Operand, graphicstate: Operand) -> None:
        """Leaves out strings that are not drawn."""
        is_unseen = self.is_hidden or is_transparent(textstate.font, graphicstate, textstate.render)
        if textstate.render != INVISIBLE_MODE and not is_unseen:
            super().render_string(textstate, seq, ncs, graphicstate)
            self._parts.append(" ")

    def render_char(self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, *args: Operand) -> float:  # noqa: ARG002 -- pdfminer.six defines them
        """Keeps the character."""
        cid = args[1]
        try:
            self._parts.append(font.to_unichr(cid))
        except PDFUnicodeNotDefined:
            self._parts.append(UNDECODABLE)
        return font.char_width(cid) * fontsize * scaling


class _Interpreter(StateInterpreter):
    """Runs the drawing commands with fewer gaps than pdfminer.six."""

    def do_TJ(self, seq: Operand) -> None:  # noqa: N802 -- the name is the drawing command
        """Shows text, after a look at what will be lost."""
        font = self.textstate.font
        strings = [part for part in seq if isinstance(part, bytes)]
        lost = sum(count_unknown(font, codes) for codes in strings)
        if lost:
            render_mode = self.textstate.render
            is_unseen = render_mode == INVISIBLE_MODE or is_transparent(font, self.graphicstate, render_mode)
            self.device.note_unread(lost, is_visible=not is_unseen)
        super().do_TJ(seq)
        if self.textstate.render > INVISIBLE_MODE:
            self.graphicstate.roughen_clip()

    # pdfminer.six reads the number of the operands from the signature.
    def do__w(self, word_space: Operand, character_space: Operand, codes: Operand) -> None:  # noqa: WPS116 -- pdfminer.six defines the name
        """Shows text on the next line, which pdfminer.six forgets here."""
        self.do_Tw(word_space)
        self.do_Tc(character_space)
        self.do__q(codes)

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
    if not isinstance(pattern, PDFStream):
        return False
    return bool(resolve1(pattern.get("PatternType")) == TILING_PATTERN)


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
