"""What is read from a PDF, in our own terms."""

import re
from array import array
from dataclasses import dataclass, fields
from operator import attrgetter
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.extraction.geometry import Area
from deterministic_parser.result import FormField

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.result import Box, Image, Leftover, Link

# What pdfminer.six writes for a character that has no Unicode value.
UNKNOWN_CID = re.compile(r"\(cid:\d+\)")


class Character(NamedTuple):
    """One character of a page. Lengths are in points, from the top left corner of the visible part of the page."""

    text: str
    # The name of the font, without the mark of a file that has only a part of it.
    font: str
    left: float
    top: float
    right: float
    bottom: float
    # The font size, which is corrected if the letters are drawn in another one. `em` is the same size along the line; it
    # differs only if the text is condensed or stretched, and gaps are measured in it.
    size: float
    em: float
    # The direction in which the text runs, in whole degrees; 0 is horizontal.
    angle: int
    # Where the character lies when the page is turned until its text is horizontal.
    baseline: float
    start: float
    end: float
    # Whether a space was drawn right before it.
    follows_space: bool

    @property
    def area(self) -> Area:
        """Tells where the character is."""
        return Area(self.left, self.top, self.right, self.bottom)


@dataclass(frozen=True, slots=True)
class CharacterTable:
    """The visible characters of a page that have a meaning.

    It has one list for each property, because a file can have millions of characters and an object for each of them
    would take too much memory.
    """

    texts: Sequence[str]
    fonts: Sequence[str]
    left: Sequence[float]
    top: Sequence[float]
    right: Sequence[float]
    bottom: Sequence[float]
    size: Sequence[float]
    em: Sequence[float]
    angle: Sequence[float]
    baseline: Sequence[float]
    start: Sequence[float]
    end: Sequence[float]
    # 1 or 0.
    follows_space: Sequence[float]

    @classmethod
    def collect(cls, characters: Sequence[Character]) -> CharacterTable:
        """Turns single characters into lists."""
        texts = [character.text for character in characters]
        fonts = [character.font for character in characters]
        getters = map(attrgetter, Character._fields[2:])
        numbers = [array("d", map(getter, characters)) for getter in getters]
        return cls(texts, fonts, *numbers)

    def __len__(self) -> int:
        """Counts the characters."""
        return len(self.texts)

    def select(self, indexes: Sequence[int]) -> CharacterTable:
        """Takes some of the characters, in the given order."""
        texts = [self.texts[index] for index in indexes]
        fonts = [self.fonts[index] for index in indexes]
        _, _, *columns = fields(self)
        numbers = []
        for column in columns:
            known = getattr(self, column.name)
            numbers.append(array("d", [known[index] for index in indexes]))
        return CharacterTable(texts, fonts, *numbers)


@dataclass(frozen=True, slots=True)
class FilledField:
    """A filled form field."""

    name: str
    text: str
    page: int | None
    box: Box | None

    def as_result(self) -> FormField:
        """Describes the field in a result."""
        return FormField(
            name=self.name,
            text=self.text,
            page=self.page,
            box=self.box,
        )


@dataclass(frozen=True, slots=True)
class ExtractedPage:
    """The content of one page."""

    number: int
    # The height of the visible part, as it is seen when the page is turned.
    height: float
    characters: CharacterTable
    # Visible characters without a valid Unicode value.
    undecodable: tuple[Leftover, ...]
    # Visible text in annotations and tiling patterns, which pdfplumber does not return.
    outside_content: tuple[Leftover, ...]
    # Letters of which it is not certain whether they only repeat another one.
    doubtful: tuple[Leftover, ...]
    invisible_count: int
    # The same characters without gaps, in the order in which they are drawn; empty if a letter of them is not known.
    invisible_text: str
    # Letters that only repeat another one.
    repeated_count: int
    # Letters without a valid Unicode value of which it is certain which ones they are.
    identified_count: int
    images: tuple[Image, ...]
    links: tuple[Link, ...]

    @property
    def unclaimable(self) -> tuple[Leftover, ...]:
        """The visible text that is not offered to the schemas, so that it always stays a leftover."""
        return self.undecodable + self.outside_content + self.doubtful


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    """The content of a PDF."""

    pages: tuple[ExtractedPage, ...]
    form_fields: tuple[FilledField, ...]

    @property
    def has_readable_text(self) -> bool:
        """Tells whether there is visible text that has a meaning; for all other files OCR may help."""
        if self.form_fields:
            return True
        return any(page.characters.texts or page.outside_content for page in self.pages)
