"""What is read from a PDF, in our own terms."""

from array import array
from dataclasses import dataclass, field, fields
from typing import TYPE_CHECKING

from deterministic_parser.result import Box, FormField, Image, Leftover, Link

if TYPE_CHECKING:
    from collections.abc import Sequence


def _numbers() -> array[float]:
    return array("d")


@dataclass(frozen=True, slots=True)
class CharacterTable:
    """The visible characters of a page that have a meaning, in the order in which they were drawn.

    One list for each property instead of one object for each character, because a file can have millions of them.
    Lengths are in points; `left`, `top`, `right` and `bottom` count from the top left corner of the visible page.
    """

    texts: list[str] = field(default_factory=list)
    left: array[float] = field(default_factory=_numbers)
    top: array[float] = field(default_factory=_numbers)
    right: array[float] = field(default_factory=_numbers)
    bottom: array[float] = field(default_factory=_numbers)
    size: array[float] = field(default_factory=_numbers)
    # Where the character lies in a page that is turned until its text is horizontal.
    angle: array[float] = field(default_factory=_numbers)
    baseline: array[float] = field(default_factory=_numbers)
    start: array[float] = field(default_factory=_numbers)
    end: array[float] = field(default_factory=_numbers)

    def __len__(self) -> int:
        """Counts the characters."""
        return len(self.texts)

    def box(self, index: int) -> Box:
        """Tells where a character is."""
        return Box(left=self.left[index], top=self.top[index], right=self.right[index], bottom=self.bottom[index])

    def select(self, indexes: Sequence[int]) -> CharacterTable:
        """Takes some of the characters, in the given order."""
        columns = (getattr(self, column.name) for column in fields(self))
        texts, *numbers = columns
        return CharacterTable(
            [texts[index] for index in indexes],
            *(array("d", [column[index] for index in indexes]) for column in numbers),
        )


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
