"""Finds out which letter a character is, if the PDF gives it no valid Unicode value.

Only certain evidence counts: a standard name of the glyph, or an outline that is exactly the one of a letter in a known
free font. If the outline stands for several letters, such as a Latin and a Cyrillic one, only a name decides. If both
contradict each other, nothing does. The width, the number of the glyph and the font's own code table prove nothing.
"""

from dataclasses import dataclass, field
from importlib import import_module
from typing import TYPE_CHECKING, Any

from pdfminer.pdfinterp import PDFResourceManager
from pdfminer.psparser import literal_name
from pdfplumber import pdf as pdfplumber_document

from deterministic_parser.extraction.glyph_names import find_stated_letter
from deterministic_parser.extraction.records import CharacterTable
from deterministic_parser.extraction.validity import is_valid

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from pdfminer.pdffont import PDFFont

    from deterministic_parser.extraction.font_program import EmbeddedGlyphs
    from deterministic_parser.extraction.records import Character
    from deterministic_parser.extraction.visibility import DrawnCharacter

# Whatever pdfminer.six passes on from a PDF.
type Entries = Mapping[str, Any]


@dataclass(slots=True)
class Reading:
    """The characters of a page, by what is known about them."""

    known: list[Character] = field(default_factory=list)
    unknown: list[Character] = field(default_factory=list)
    # How many of the known ones have no valid Unicode value.
    identified_count: int = 0

    @property
    def table(self) -> CharacterTable:
        """The known characters, which the schemas can claim."""
        return CharacterTable.collect(self.known)

    @classmethod
    def sort(cls, characters: Iterable[DrawnCharacter]) -> Reading:
        """Looks for the letter only where there is no valid value, so a valid one is never replaced."""
        reading = cls()
        for one in characters:
            if is_valid(one.character.text):
                reading.known.append(one.character)
                continue
            letter = one.letter.font_letters.find(one.letter.code)
            if letter is None:
                reading.unknown.append(one.character)
            else:
                reading.known.append(one.character._replace(text=letter))
                reading.identified_count += 1
        return reading


class FontLetters:
    """The letters of a font, as far as the font itself tells them. It is opened only when a letter is asked for."""

    def __init__(self, entries: Entries) -> None:
        """Takes what the PDF states about the font."""
        self._entries = entries
        self._known: dict[int, str | None] = {}
        self._glyphs: EmbeddedGlyphs | None = None

    def find(self, code: int) -> str | None:
        """Returns the letter with a code, or nothing if it is not certain."""
        if code not in self._known:
            self._known[code] = self._search(code)
        return self._known[code]

    def _search(self, code: int) -> str | None:
        try:
            return self._identify(code)
        except MemoryError:
            # It is a limit of the file.
            raise
        except Exception:  # noqa: BLE001 -- a damaged font makes fontTools raise anything
            return None

    def _identify(self, code: int) -> str | None:
        kind = literal_name(self._entries.get("Subtype"))
        if kind == "Type3":
            # Its names are only the keys of its drawings, so a drawing of anything may be called "B".
            return None
        if not kind.startswith("CIDFont"):
            return find_stated_letter(self._entries, code)
        if self._glyphs is None:
            # Loading it takes time that a normal file must not pay for.
            module = import_module("deterministic_parser.extraction.font_program")
            self._glyphs = module.EmbeddedGlyphs(self._entries)
        return self._glyphs.identify(code)


class _FontManager(PDFResourceManager):
    """Lets each font keep what the PDF states about it."""

    def get_font(self, objid: object, spec: Mapping[str, object]) -> PDFFont:  # noqa: WPS615 -- pdfminer.six defines the name
        """Returns a font, which is made only once if it has a number."""
        font: Any = super().get_font(objid, spec)
        # A composite font consists of another one, which was here before and knows more.
        if not hasattr(font, "letters"):
            font.letters = FontLetters(spec)
        return font  # type: ignore[no-any-return]  # only its new attribute has no type


# pdfplumber has no other way to replace it.
pdfplumber_document.PDFResourceManager = _FontManager  # type: ignore[attr-defined]
