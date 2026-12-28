"""Extends how pdfplumber runs the drawing commands of a page, for what it does not report itself.

pdfminer.six leaves out text without a word: a string without a font, codes that it does not know, and tiling patterns.
All of it is noted here, so that such a page is never complete. It also forgets how a character was drawn, which says
whether anybody can see it.
"""

from dataclasses import dataclass
from math import copysign, hypot
from typing import TYPE_CHECKING, Any

from pdfminer.cmapdb import IdentityCMap, IdentityCMapByte
from pdfminer.layout import LTRect
from pdfminer.pdfdevice import PDFTextDevice
from pdfminer.pdffont import PDFCIDFont, PDFType3Font, PDFUnicodeNotDefined
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdftypes import PDFObjRef, PDFStream, dict_value, list_value, num_value, resolve1
from pdfminer.psparser import literal_name
from pdfplumber import page as pdfplumber_page

if TYPE_CHECKING:
    from pdfminer.pdffont import PDFFont
    from pdfminer.pdfpage import PDFPage
    from pdfminer.utils import Matrix

INVISIBLE_MODE = 3
CLIP_MODE = 7
TILING_PATTERN = 1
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


class _PageDevice(pdfplumber_page.PDFPageAggregatorWithMarkedContent):
    """Collects the objects of a page."""

    def __init__(self, *args: Operand, **options: Operand) -> None:
        super().__init__(*args, **options)
        self.pattern_texts: dict[object, str] = {}
        self._unread = Unread()
        self._render_mode = 0

    def note_unread(self, code_count: int, render_mode: int) -> None:
        """Notes codes that will not become characters."""
        if render_mode == INVISIBLE_MODE:
            self._unread.invisible_codes += code_count
        else:
            self._unread.visible_codes += code_count

    def render_string(self, textstate: Operand, *args: Operand) -> None:
        """Remembers the render mode, which pdfminer.six does not pass on to the characters."""
        self._render_mode = textstate.render
        super().render_string(textstate, *args)

    def render_char(self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, *args: Operand) -> float:
        """Adds to the character what a page needs to know about it."""
        advance: float = super().render_char(matrix, font, fontsize, scaling, *args)
        character: Operand = self.cur_item._objs[-1]  # noqa: SLF001 -- this is where the character was added
        character.render_mode = self._render_mode
        stretch = hypot(*matrix[2:4])
        character.font_size = abs(fontsize) * stretch
        character.direction = copysign(1, fontsize * scaling)
        character.is_drawing = isinstance(font, PDFType3Font)
        return advance

    def paint_path(self, gstate: Operand, stroke: Operand, fill: Operand, evenodd: Operand, path: Operand) -> None:
        """Marks the rectangles that were drawn alone; several in one path may leave a hole."""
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


class _TextCollector(PDFTextDevice):
    """Collects only the text of a drawing."""

    def __init__(self, resources: PDFResourceManager) -> None:
        super().__init__(resources)
        self.pattern_texts: dict[object, str] = {}
        self._parts: list[str] = []

    @property
    def text(self) -> str:
        """Everything that was drawn, with one space between two strings."""
        drawn = [*self._parts, *self.pattern_texts.values()]
        return " ".join("".join(drawn).split())

    def note_unread(self, code_count: int, render_mode: int) -> None:
        """Keeps a mark for each code that will not become a character."""
        if render_mode != INVISIBLE_MODE:
            self._parts.append(UNDECODABLE * code_count)

    def render_string(self, textstate: Operand, *args: Operand) -> None:
        """Leaves out strings that are not drawn."""
        if textstate.render != INVISIBLE_MODE:
            super().render_string(textstate, *args)
            self._parts.append(" ")

    def render_char(self, matrix: Matrix, font: PDFFont, fontsize: float, scaling: float, *args: Operand) -> float:  # noqa: ARG002 -- pdfminer.six defines them
        """Keeps the character."""
        cid = args[1]
        try:
            self._parts.append(font.to_unichr(cid))
        except PDFUnicodeNotDefined:
            self._parts.append(UNDECODABLE)
        return font.char_width(cid) * fontsize * scaling


class _Interpreter(PDFPageInterpreter):
    """Runs the drawing commands with fewer gaps than pdfminer.six."""

    device: _PageDevice | _TextCollector
    inherited: _Interpreter | None = None

    def subinterp(self) -> _Interpreter:
        """Lets a drawing start with the font and the colours of the page that draws it."""
        inner: _Interpreter = super().subinterp()  # type: ignore[assignment]
        inner.inherited = self
        return inner

    def init_state(self, ctm: Matrix) -> None:
        """Sets the state at the start of a drawing."""
        super().init_state(ctm)
        if self.inherited is not None:
            self.textstate = self.inherited.textstate.copy()
            self.graphicstate = self.inherited.graphicstate.copy()

    def do_gs(self, name: object) -> None:
        """Takes the font from a graphics state, the only entry that matters for text."""
        states = dict_value(self.resources.get("ExtGState", {}))
        state = dict_value(states.get(literal_name(name), {}))
        setting = list_value(state.get("Font", []))
        if setting:
            reference, size = setting
            number = reference.objid if isinstance(reference, PDFObjRef) else None
            self.textstate.font = self.rsrcmgr.get_font(number, dict_value(reference))
            self.textstate.fontsize = num_value(size)

    def do_TJ(self, seq: Operand) -> None:  # noqa: N802 -- the name is the drawing command
        """Shows text, after a look at what will be lost."""
        font = self.textstate.font
        strings = [part for part in seq if isinstance(part, bytes)]
        lost = sum(_count_unknown(font, codes) for codes in strings)
        if lost:
            self.device.note_unread(lost, self.textstate.render)
        super().do_TJ(seq)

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


def _count_unknown(font: PDFFont | None, codes: bytes) -> int:
    """Counts the bytes of a string that pdfminer.six would pass over."""
    if font is None:
        return len(codes)
    if not isinstance(font, PDFCIDFont):
        return 0
    if isinstance(font.cmap, IdentityCMap):
        # Each code has two bytes, except in a table for single bytes.
        return 0 if isinstance(font.cmap, IdentityCMapByte) else len(codes) % 2
    unknown = 0
    # A code of several bytes leads through several tables.
    root = getattr(font.cmap, "code2cid", {})
    table = root
    for code in codes:
        found = table.get(code)
        unknown += found is None
        table = found if isinstance(found, dict) else root
    return unknown + (table is not root)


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
