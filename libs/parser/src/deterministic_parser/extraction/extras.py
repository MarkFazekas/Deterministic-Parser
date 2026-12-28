"""Reads what lies on top of the content of a page: links, form fields and other annotations."""

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from pdfminer.pdftypes import PDFObjRef, PDFStream, dict_value, int_value, list_value, resolve1
from pdfminer.psparser import PSLiteral, literal_name
from pdfminer.utils import decode_text

from deterministic_parser.extraction.interpreter import collect_text
from deterministic_parser.extraction.layers import is_switched_off
from deterministic_parser.extraction.records import FilledField
from deterministic_parser.result import Leftover, Link
from deterministic_parser.wording import squash

if TYPE_CHECKING:
    from collections.abc import Iterator

    from pdfminer.pdfinterp import PDFResourceManager

    from deterministic_parser.extraction.geometry import Frame
    from deterministic_parser.result import Box

Dictionary = dict[str, Any]

CORNER_NUMBERS = 4
HIDDEN_FLAG = 2
NO_VIEW_FLAG = 32
PUSH_BUTTON_FLAG = 65536
# More levels than any form has; it stops a field that is its own parent.
MAX_FIELD_DEPTH = 32
MARKUP = re.compile("<[^>]*>")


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
        is_hidden = flags & HIDDEN_FLAG or flags & NO_VIEW_FLAG
        if is_hidden or is_switched_off(self.entries.get("OC")):
            return False
        return self.kind != "Popup"

    def read_link(self) -> Link:
        """Reads where a link leads."""
        action = dict_value(self.entries.get("A", {}))
        address = resolve1(action.get("URI"))
        url = decode_text(address) if isinstance(address, bytes) else None
        return Link(page=self.page, box=self.box, url=url)

    def read_text(self, manager: PDFResourceManager, filled: FilledField | None) -> Leftover | None:
        """Reads the text that the annotation shows, unless it is the content of its form field."""
        appearance = self._find_appearance()
        text = collect_text(manager, appearance, {}) if appearance else self._read_own_text()
        shown = squash(text)
        if not shown or self._is_mark(shown):
            return None
        if filled is not None and squash(filled.text) == shown:
            return None
        return Leftover(text=text, page=self.page, box=self.box)

    def _find_appearance(self) -> PDFStream | None:
        appearances = dict_value(self.entries.get("AP", {}))
        appearance = resolve1(appearances.get("N"))
        if isinstance(appearance, dict):
            state = _read_name(self.entries.get("AS"))
            appearance = resolve1(appearance.get(state))
        return appearance if isinstance(appearance, PDFStream) else None

    def _read_own_text(self) -> str:
        """Reads the text that a viewer draws by itself when the PDF has no drawing of the annotation."""
        entries = self.entries
        if self.kind == "FreeText":
            formatted = _read_text(entries.get("RC"))
            return _read_text(entries.get("Contents")) or MARKUP.sub("", formatted)
        if self.kind == "Line" and resolve1(entries.get("Cap")):
            return _read_text(entries.get("Contents"))
        if self.kind == "Redact":
            return _read_text(entries.get("OverlayText"))
        if _is_push_button(entries):
            look = dict_value(entries.get("MK", {}))
            return _read_text(look.get("CA"))
        return ""

    def _is_mark(self, shown: str) -> bool:
        """Tells whether it is only the mark or the empty box of a check box, which many fonts have as a letter."""
        if _is_push_button(self.entries):
            return False
        return _read_kind(self.entries) == "Btn" and len(shown) == 1


def read_annotations(references: object, page: int, frame: Frame) -> Iterator[Annotation]:
    """Reads the annotations of a page."""
    for reference in list_value(references or []):
        entries = dict_value(reference)
        corners = list_value(entries.get("Rect", []))
        # An annotation without a place is not shown.
        if len(corners) == CORNER_NUMBERS:
            yield Annotation(entries, page, frame.place_raw(corners).box)


def read_field(
    entries: Dictionary,
    page: int | None = None,
    box: Box | None = None,
) -> FilledField | None:
    """Reads a form field, unless it is empty or cannot be filled."""
    kind = _read_kind(entries)
    text = ""
    if kind == "Btn" and not _is_push_button(entries):
        text = _read_check_box(entries)
    elif kind in {"Tx", "Ch"}:
        text = _read_values(entries)
    if not text.strip():
        return None
    return FilledField(_read_field_name(entries), text, page, box)


def walk_fields(form: object) -> Iterator[Dictionary]:
    """Finds the fields of a document that have no fields below them."""
    fields = dict_value(form).get("Fields", [])
    waiting = list(list_value(fields))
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


def _read_kind(entries: Dictionary) -> str:
    return _read_name(_inherit(entries, "FT"))


def _is_push_button(entries: Dictionary) -> bool:
    flags = int_value(_inherit(entries, "Ff") or 0)
    return _read_kind(entries) == "Btn" and bool(flags & PUSH_BUTTON_FLAG)


def _read_check_box(entries: Dictionary) -> str:
    state = entries.get("AS") or _inherit(entries, "V")
    name = _read_name(state)
    return "" if name == "Off" else name


def _read_values(entries: Dictionary) -> str:
    stored = _inherit(entries, "V")
    chosen = stored if isinstance(stored, list) else [stored]
    shown = dict(_read_options(entries))
    texts = [_read_text(choice) for choice in chosen]
    return "\n".join(shown.get(text, text) for text in texts)


def _read_options(entries: Dictionary) -> Iterator[tuple[str, str]]:
    """Reads the choices that show another text than the one they store."""
    for reference in _inherit(entries, "Opt") or []:
        option = resolve1(reference)
        if isinstance(option, list) and len(option) > 1:
            yield _read_text(option[0]), _read_text(option[1])


def _read_field_name(entries: Dictionary) -> str:
    names = [level.get("T") for level in _climb(entries)]
    known = filter(None, map(_read_text, reversed(names)))
    return ".".join(known)


def _inherit(entries: Dictionary, key: str) -> Any:  # noqa: ANN401 -- a PDF may have anything there
    stored = (level[key] for level in _climb(entries) if key in level)
    return resolve1(next(stored, None))


def _climb(entries: Dictionary) -> Iterator[Dictionary]:
    level = entries
    for _ in range(MAX_FIELD_DEPTH):
        yield level
        if "Parent" not in level:
            break
        level = dict_value(level["Parent"])


def _read_text(reference: object) -> str:
    text = resolve1(reference)
    if isinstance(text, PDFStream):
        text = text.get_data()
    return decode_text(text) if isinstance(text, bytes) else _read_name(text)


def _read_name(name: object) -> str:
    literal = resolve1(name)
    return str(literal_name(literal)) if isinstance(literal, PSLiteral) else ""
