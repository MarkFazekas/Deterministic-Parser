"""Reads what lies on top of the content of a page: links, form fields and other annotations."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pdfminer.pdftypes import PDFObjRef, PDFStream, dict_value, int_value, list_value, resolve1
from pdfminer.psparser import PSLiteral, literal_name
from pdfminer.utils import decode_text

from deterministic_parser.extraction.interpreter import collect_text
from deterministic_parser.extraction.records import FilledField
from deterministic_parser.result import Leftover, Link

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.pdfinterp import PDFResourceManager

    from deterministic_parser.extraction.geometry import Frame
    from deterministic_parser.result import Box

Dictionary = dict[str, Any]

CORNER_NUMBERS = 4
HIDDEN_FLAG = 2
NO_VIEW_FLAG = 32
PUSH_BUTTON_FLAG = 1 << 16
# More levels than any form has; it stops a field that is its own parent.
MAX_FIELD_DEPTH = 32


@dataclass(frozen=True, slots=True)
class Annotation:
    """One annotation of a page."""

    entries: Dictionary
    page: int
    box: Box

    @property
    def kind(self) -> str:
        """The kind, such as Link or Widget."""
        return _read_name(self.entries.get("Subtype"))

    @property
    def is_visible(self) -> bool:
        """Tells whether a viewer shows it."""
        flags = int_value(self.entries.get("F", 0))
        return not flags & (HIDDEN_FLAG | NO_VIEW_FLAG) and self.kind != "Popup"

    def read_link(self) -> Link:
        """Reads where a link leads."""
        action = dict_value(self.entries.get("A", {}))
        address = resolve1(action.get("URI"))
        return Link(page=self.page, box=self.box, url=decode_text(address) if isinstance(address, bytes) else None)

    def read_text(self, manager: PDFResourceManager) -> Leftover | None:
        """Reads the text that the annotation shows and that is not part of the content of the page."""
        appearance = self._find_appearance()
        if appearance is not None:
            text = collect_text(manager, appearance, {})
        elif self.kind == "FreeText":
            # A viewer draws it from the text itself.
            text = _read_text(self.entries.get("Contents"))
        else:
            text = ""
        return Leftover(text=text, page=self.page, box=self.box) if text.strip() else None

    def _find_appearance(self) -> PDFStream | None:
        appearance = resolve1(dict_value(self.entries.get("AP", {})).get("N"))
        if isinstance(appearance, dict):
            appearance = resolve1(appearance.get(_read_name(self.entries.get("AS"))))
        return appearance if isinstance(appearance, PDFStream) else None


def read_annotations(references: object, page: int, frame: Frame) -> Iterator[Annotation]:
    """Reads the annotations of a page."""
    for reference in list_value(references or []):
        entries = dict_value(reference)
        # An annotation without a place is not shown.
        if len(list_value(entries.get("Rect", []))) == CORNER_NUMBERS:
            yield Annotation(entries, page, frame.place_raw(entries["Rect"]).box)


def read_field(entries: Dictionary, page: int | None = None, box: Box | None = None) -> FilledField | None:
    """Reads a form field, unless it is empty or cannot be filled."""
    kind = _read_name(_inherit(entries, "FT"))
    if kind == "Btn":
        text = _read_button(entries)
    elif kind in {"Tx", "Ch"}:
        text = _read_values(entries)
    else:
        text = ""
    return FilledField(_read_field_name(entries), text, page, box) if text.strip() else None


def walk_fields(form: object) -> Iterator[Dictionary]:
    """Finds the fields of a document that have no fields below them."""
    waiting = [*list_value(dict_value(form).get("Fields", []))]
    seen: set[int] = set()
    while waiting:
        reference = waiting.pop(0)
        number = reference.objid if isinstance(reference, PDFObjRef) else id(reference)
        if number in seen:
            continue
        seen.add(number)
        entries = dict_value(reference)
        children = list_value(entries.get("Kids", []))
        waiting += children
        if not children:
            yield entries


def _read_button(entries: Dictionary) -> str:
    if int_value(_inherit(entries, "Ff") or 0) & PUSH_BUTTON_FLAG:
        return ""
    state = _read_name(entries.get("AS") or _inherit(entries, "V"))
    return "" if state == "Off" else state


def _read_values(entries: Dictionary) -> str:
    content = _inherit(entries, "V")
    chosen = content if isinstance(content, list) else [content]
    # A choice may show another text than the one it stores.
    options = [list_value(option) for option in _inherit(entries, "Opt") or [] if isinstance(resolve1(option), list)]
    shown = {_read_text(option[0]): _read_text(option[1]) for option in options if len(option) > 1}
    texts = [_read_text(choice) for choice in chosen]
    return "\n".join(shown.get(text, text) for text in texts)


def _read_field_name(entries: Dictionary) -> str:
    names = [_read_text(level["T"]) for level in _climb(entries) if "T" in level]
    return ".".join(reversed(names))


def _inherit(entries: Dictionary, key: str) -> Any:  # noqa: ANN401 -- a PDF may have anything there
    return next((resolve1(level[key]) for level in _climb(entries) if key in level), None)


def _climb(entries: Dictionary) -> Iterator[Dictionary]:
    level = entries
    for _ in range(MAX_FIELD_DEPTH):
        yield level
        if "Parent" not in level:
            break
        level = dict_value(level["Parent"])


def _read_text(content: object) -> str:
    text = resolve1(content)
    if isinstance(text, PDFStream):
        text = text.get_data()
    return decode_text(text) if isinstance(text, bytes) else _read_name(text)


def _read_name(name: object) -> str:
    literal = resolve1(name)
    return str(literal_name(literal)) if isinstance(literal, PSLiteral) else ""
