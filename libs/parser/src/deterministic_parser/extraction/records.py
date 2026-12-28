"""What is read from a PDF, in our own terms."""

from array import array
from dataclasses import dataclass, fields
from operator import attrgetter
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.result import Box, FormField, Image, Leftover, Link

if TYPE_CHECKING:
    from collections.abc import Sequence


class Character(NamedTuple):
    """One character of a page. Lengths are in points, from the top left corner of the visible part of the page."""

    text: str
    left: float
    top: float
    right: float
    bottom: float
    size: float
    # The direction in which the text runs, in whole degrees; 0 is horizontal.
    angle: int
    # Where the character lies when the page is turned until its text is horizontal.
    baseline: float
    start: float
    end: float

    @property
    def box(self) -> Box:
        """Tells where the character is."""
        return Box(left=self.left, top=self.top, right=self.right, bottom=self.bottom)


@dataclass(frozen=True, slots=True)
class CharacterTable:
    """The visible characters of a page that have a meaning.

    It has one list for each property, because a file can have millions of characters and an object for each of them
    would take too much memory.
    """

    texts: Sequence[str]
    left: Sequence[float]
    top: Sequence[float]
    right: Sequence[float]
    bottom: Sequence[float]
    size: Sequence[float]
    angle: Sequence[float]
    baseline: Sequence[float]
    start: Sequence[float]
    end: Sequence[float]

    @classmethod
    def collect(cls, characters: Sequence[Character]) -> CharacterTable:
        """Turns single characters into lists."""
        texts = [character.text for character in characters]
        columns = [attrgetter(name) for name in Character._fields[1:]]
        return cls(texts, *(array("d", map(column, characters)) for column in columns))

    def __len__(self) -> int:
        """Counts the characters."""
        return len(self.texts)

    def select(self, indexes: Sequence[int]) -> CharacterTable:
        """Takes some of the characters, in the given order."""
        texts, *columns = (getattr(self, column.name) for column in fields(self))
        chosen = (array("d", [column[index] for index in indexes]) for column in columns)
        return CharacterTable([texts[index] for index in indexes], *chosen)


@dataclass(frozen=True, slots=True)
class FilledField:
    """A filled form field."""

    name: str
    text: str
    page: int | None
    box: Box | None

    def as_result(self) -> FormField:
        """Describes the field in a result."""
        return FormField(name=self.name, text=self.text, page=self.page, box=self.box)


@dataclass(frozen=True, slots=True)
class ExtractedPage:
    """The content of one page."""

    number: int
    characters: CharacterTable
    # Visible characters without a valid Unicode value.
    undecodable: tuple[Leftover, ...]
    # Visible text in annotations and tiling patterns, which pdfplumber does not return.
    outside_content: tuple[Leftover, ...]
    invisible_count: int
    images: tuple[Image, ...]
    links: tuple[Link, ...]

    @property
    def unclaimable(self) -> tuple[Leftover, ...]:
        """The visible text that is not offered to the schemas, so that it always stays a leftover."""
        return self.undecodable + self.outside_content


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    """The content of a PDF."""

    pages: tuple[ExtractedPage, ...]
    form_fields: tuple[FilledField, ...]

    @property
    def has_readable_text(self) -> bool:
        """Tells whether there is visible text that has a meaning; for all other files OCR may help."""
        return bool(self.form_fields) or any(page.characters.texts or page.outside_content for page in self.pages)
