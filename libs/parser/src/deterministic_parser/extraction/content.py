"""Reads what the drawing commands of a page draw."""

from functools import cached_property
from typing import TYPE_CHECKING
from unicodedata import category

from deterministic_parser.extraction.drawn_objects import DrawingReader
from deterministic_parser.extraction.interpreter import UNDECODABLE, Unread
from deterministic_parser.extraction.losses import count_missing
from deterministic_parser.extraction.overprint import find_overprint
from deterministic_parser.extraction.records import UNKNOWN_CID, Character, CharacterTable
from deterministic_parser.extraction.tight_pairs import separate_tight_pairs
from deterministic_parser.extraction.visibility import find_invisible
from deterministic_parser.result import Image, Leftover

if TYPE_CHECKING:
    from pdfminer.layout import LTPage

    from deterministic_parser.extraction.geometry import Area, Frame
    from deterministic_parser.extraction.pdfium import SecondOpinion
    from deterministic_parser.extraction.visibility import DrawnCharacter

# Control characters, halves of a character, and code points without a meaning. Private use is allowed, because the
# bullets of Word have it.
INVALID_CATEGORIES = frozenset(("Cc", "Cs", "Cn"))


class PageContent:
    """The characters and images that a page draws, as far as they are visible."""

    def __init__(self, layout: LTPage, frame: Frame, opinion: SecondOpinion) -> None:
        """Reads the objects of the page."""
        self._page: int = layout.pageid
        self._area = frame.area
        reader = DrawingReader(frame)
        reader.read(layout)
        self._images = reader.images
        self._drawing = reader.drawing
        self._unread: Unread = layout.unread  # type: ignore[attr-defined]  # our interpreter adds it
        with opinion.open_page(self._page - 1, frame) as page_opinion:
            separate_tight_pairs(self._drawing.characters, page_opinion)
            self._invisible = find_invisible(self._drawing, page_opinion)
            drawn = self._drawing.characters
            self._overprint = find_overprint(drawn, page_opinion)
            # It finds whatever pdfplumber lost without our noticing.
            unread_count = self._unread.visible_codes + self._unread.invisible_codes
            missing_count = count_missing(drawn, self._overprint, page_opinion)
            self._missing_count = max(0, missing_count - unread_count)
            if self._invisible and (self._overprint.repeated or self._overprint.doubtful):
                # A letter may repeat one that cannot be seen, and then it is the only one.
                self._overprint = find_overprint(self._seen, page_opinion)
        # How many visible characters only repeat another one.
        self.repeated_count = len(self._overprint.repeated)

    @property
    def invisible_count(self) -> int:
        """How many characters cannot be seen."""
        return len(self._invisible) + self._unread.invisible_codes

    @property
    def doubtful(self) -> tuple[Leftover, ...]:
        """The visible characters that may repeat another one or not."""
        positions = sorted(self._overprint.doubtful)
        unclear = [self._seen[position].character for position in positions]
        return tuple(self._describe(character.text, character.area) for character in unclear)

    @property
    def images(self) -> tuple[Image, ...]:
        """The images."""
        boxes = [area.box for area in self._images]
        return tuple(Image(page=self._page, box=box) for box in boxes)

    @property
    def readable(self) -> CharacterTable:
        """The visible characters that have a valid Unicode value."""
        valid = [character for character in self._visible if _is_valid(character.text)]
        return CharacterTable.collect(valid)

    @property
    def undecodable(self) -> tuple[Leftover, ...]:
        """The visible characters that have none; for those that were lost, only their number is known."""
        invalid = (character for character in self._visible if not _is_valid(character.text))
        leftovers = [self._describe(character.text, character.area) for character in invalid]
        lost_count = self._unread.visible_codes + self._missing_count
        if lost_count:
            leftovers.append(self._describe(UNDECODABLE * lost_count, self._area))
        return tuple(leftovers)

    @property
    def pattern_texts(self) -> tuple[Leftover, ...]:
        """The texts of the tiling patterns, of which only the page is known."""
        texts = filter(None, self._unread.pattern_texts)
        return tuple(self._describe(text, self._area) for text in texts)

    @cached_property
    def _seen(self) -> list[DrawnCharacter]:
        drawn = enumerate(self._drawing.characters)
        return [one for index, one in drawn if index not in self._invisible]

    @cached_property
    def _visible(self) -> list[Character]:
        left_out = self._overprint.repeated | self._overprint.doubtful
        seen = enumerate(self._seen)
        return [one.character for index, one in seen if index not in left_out]

    def _describe(self, text: str, area: Area) -> Leftover:
        return Leftover(text=text or UNDECODABLE, page=self._page, box=area.box)


def _is_valid(text: str) -> bool:
    if len(text) == 1 and text.isascii():
        return text.isprintable()
    if not text or UNDECODABLE in text or UNKNOWN_CID.fullmatch(text):
        return False
    return not INVALID_CATEGORIES.intersection(map(category, text))
