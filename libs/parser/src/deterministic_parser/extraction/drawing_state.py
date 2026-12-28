"""Follows the commands that decide whether what is drawn can be seen: layers, transparency and clips."""

from typing import Any

from pdfminer.pdfinterp import PDFPageInterpreter
from pdfminer.pdftypes import PDFObjRef, PDFStream, dict_value, list_value, num_value, resolve1
from pdfminer.psparser import literal_name
from pdfminer.utils import MATRIX_IDENTITY, Matrix, mult_matrix

from deterministic_parser.extraction.graphics import GraphicState, outline
from deterministic_parser.extraction.layers import is_switched_off

# Whatever pdfminer.six passes on from a PDF.
Operand = Any


class LayerInterpreter(PDFPageInterpreter):
    """Tells the device whether what it gets belongs to something that is hidden as a whole."""

    device: Operand
    graphicstate: GraphicState

    def init_state(self, ctm: Matrix) -> None:
        """Sets the state at the start of a drawing."""
        super().init_state(ctm)
        self.graphicstate = GraphicState()
        # For each open mark, whether its content is hidden.
        self._marks: list[bool] = [self.device.is_hidden]
        # The image or form that is being drawn.
        self.drawing: Operand = None

    def do_BMC(self, tag: Operand) -> None:  # noqa: N802 -- the name is the drawing command
        """Starts a mark, which changes nothing."""
        super().do_BMC(tag)
        self._marks.append(self._marks[-1])

    def do_BDC(self, tag: Operand, props: Operand) -> None:  # noqa: N802 -- the name is the drawing command
        """Starts a mark, which may put its content into a layer."""
        super().do_BDC(tag, props)
        is_off = False
        if literal_name(tag) == "OC":
            layers = dict_value(self.resources.get("Properties", {}))
            is_off = is_switched_off(layers.get(literal_name(props)))
        self._marks.append(self._marks[-1] or is_off)
        self.device.is_hidden = self._marks[-1]

    def do_EMC(self) -> None:  # noqa: N802 -- the name is the drawing command
        """Ends a mark."""
        super().do_EMC()
        if len(self._marks) > 1:
            self._marks.pop()
        self.device.is_hidden = self._marks[-1]

    def do_Do(self, xobjid_arg: Operand) -> None:  # noqa: N802 -- the name is the drawing command
        """Draws an image or a form, unless it is an image that is hidden."""
        self.drawing = resolve1(self.xobjmap.get(literal_name(xobjid_arg)))
        if isinstance(self.drawing, PDFStream):
            is_hidden = self._marks[-1] or self._is_hidden(self.drawing)
            self.device.is_hidden = is_hidden
            kind = self.drawing.get("Subtype")
            if not is_hidden or literal_name(kind) != "Image":
                super().do_Do(xobjid_arg)
            self.device.is_hidden = self._marks[-1]

    def do_EI(self, image: Operand) -> None:  # noqa: N802 -- the name is the drawing command
        """Draws an image that is written between the commands, unless it is hidden."""
        if not self.device.is_hidden:
            super().do_EI(image)

    def _is_hidden(self, drawing: PDFStream) -> bool:
        is_transparent = _is_group(drawing) and self.graphicstate.fill_alpha <= 0
        return is_transparent or is_switched_off(drawing.get("OC"))


class StateInterpreter(LayerInterpreter):
    """Keeps the graphics state, also of a form, which starts with the one of the page that draws it."""

    inherited: StateInterpreter | None = None

    def subinterp(self) -> StateInterpreter:
        """Lets a drawing start with the font and the colours of the page that draws it."""
        inner: StateInterpreter = super().subinterp()  # type: ignore[assignment]
        inner.inherited = self
        return inner

    def init_state(self, ctm: Matrix) -> None:
        """Sets the state at the start of a drawing."""
        super().init_state(ctm)
        if self.inherited is not None:
            self.textstate = self.inherited.textstate.copy()
            self.graphicstate = self.inherited.graphicstate.copy()
            self._enter(self.inherited.drawing)

    def do_BT(self) -> None:  # noqa: N802 -- the name is the drawing command
        """Starts a text at the origin."""
        super().do_BT()
        # A new object, because the device takes the same one for the same line.
        self.textstate.matrix = mult_matrix(MATRIX_IDENTITY, MATRIX_IDENTITY)

    def do_W(self) -> None:  # noqa: N802 -- the name is the drawing command
        """Limits what follows to the current path."""
        self.graphicstate.add_clip(self.curpath, self.ctm)

    def do_W_a(self) -> None:  # noqa: N802 -- the name is the drawing command
        """Does the same with another rule for what is inside."""
        self.do_W()

    def do_gs(self, name: object) -> None:
        """Takes the entries that matter for text from a graphics state."""
        states = dict_value(self.resources.get("ExtGState", {}))
        entries = dict_value(states.get(literal_name(name), {}))
        setting = list_value(entries.get("Font", []))
        if setting:
            reference, size = setting
            number = reference.objid if isinstance(reference, PDFObjRef) else None
            self.textstate.font = self.rsrcmgr.get_font(number, dict_value(reference))
            self.textstate.fontsize = num_value(size)
        self.graphicstate.change_transparency(entries)
        line_width = resolve1(entries.get("LW"))
        if line_width is not None:
            self.do_w(line_width)

    def do_w(self, linewidth: Operand) -> None:
        """Sets the width of lines, which outlined letters have too."""
        super().do_w(linewidth)
        if isinstance(linewidth, int | float):
            self.graphicstate.line_width = abs(linewidth)

    def _enter(self, form: PDFStream) -> None:
        """Changes the state in the way in which the form does it before its first command."""
        numbers = list_value(form["BBox"])
        left, bottom, right, top = map(num_value, numbers)
        # Viewers do not agree on a form without a size.
        if left != right and bottom != top:
            self.graphicstate.add_clip(outline(left, bottom, right, top), self.ctm)
        if _is_group(form):
            self.graphicstate.fill_alpha = 1
            self.graphicstate.stroke_alpha = 1


def _is_group(form: PDFStream) -> bool:
    """Tells whether a form is made transparent as a whole."""
    group = resolve1(form.get("Group"))
    if not isinstance(group, dict):
        return False
    kind = resolve1(group.get("S"))
    return literal_name(kind) == "Transparency"
