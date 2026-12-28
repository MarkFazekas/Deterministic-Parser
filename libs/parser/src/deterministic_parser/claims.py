"""Remembers what a candidate has read and which characters it has accounted for."""

from typing import TYPE_CHECKING

from deterministic_parser.extraction import FilledField
from deterministic_parser.result import Box, FormField, Leftover, ParseWarning, VariableText
from deterministic_parser.text import PageLayout, SchemaError, Text

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.extraction import ExtractedDocument

Claimable = Text | FilledField


class LaidOutDocument:
    """A document whose pages are put in reading order when somebody needs them, once for all candidates."""

    def __init__(self, extracted: ExtractedDocument) -> None:
        """Keeps what was read from the PDF."""
        self.extracted = extracted
        self._pages: dict[int, PageLayout] = {}

    @property
    def pages(self) -> Iterator[PageLayout]:
        """The pages in order."""
        return (self.lay_out(index) for index in range(len(self.extracted.pages)))

    def lay_out(self, index: int) -> PageLayout:
        """Puts one page in reading order."""
        if index not in self._pages:
            page = self.extracted.pages[index]
            self._pages[index] = PageLayout(page.number, page.characters)
        return self._pages[index]


class Progress:
    """What one candidate has read so far. It stays when the candidate fails."""

    def __init__(self, document: LaidOutDocument) -> None:
        """Starts with nothing."""
        self.data: dict[str, object] = {}
        self.variable_texts: list[VariableText] = []
        self.warnings: list[ParseWarning] = []
        # It stays even if the schema catches the error.
        self.double_claim: str | None = None
        self._document = document
        self._characters = [bytearray(len(page.characters)) for page in document.extracted.pages]
        self._fields: set[FilledField] = set()

    def claim(self, parts: Sequence[Claimable]) -> None:
        """Accounts for all characters of the parts, or for none if one of them is claimed already."""
        fields = [part for part in parts if isinstance(part, FilledField)]
        texts = [part for part in parts if isinstance(part, Text)]
        places = [(text.page - 1, index) for text in texts for index in text.indexes]
        is_twice = len({*places}) < len(places) or any(self._characters[page][index] for page, index in places)
        if is_twice or len({*fields}) < len(fields) or self._fields.intersection(fields):
            claimed = " ".join(part.text for part in parts)
            self.double_claim = f'"{claimed}" on page {parts[0].page} has characters that are claimed already'
            raise SchemaError(self.double_claim)
        for page, index in places:
            self._characters[page][index] = 1
        self._fields.update(fields)

    def count_leftovers(self) -> int:
        """Counts the characters that are not accounted for."""
        unclaimed = sum(claimed.count(0) for claimed in self._characters)
        return unclaimed + sum(
            len("".join(leftover.text.split()))
            for page in self._document.extracted.pages
            for leftover in page.unclaimable
        )

    def list_leftovers(self) -> tuple[Leftover, ...]:
        """Lists the characters that are not accounted for; neighbours are together."""
        leftovers: list[Leftover] = []
        for number, page in enumerate(self._document.extracted.pages):
            if 0 in self._characters[number]:
                leftovers += _describe(self._document.lay_out(number), self._characters[number])
            leftovers += page.unclaimable
        return tuple(leftovers)

    def list_form_fields(self) -> tuple[FormField, ...]:
        """Lists the filled form fields that are not accounted for."""
        filled = self._document.extracted.form_fields
        return tuple(field.as_result() for field in filled if field not in self._fields)


def _describe(layout: PageLayout, claimed: bytearray) -> Iterator[Leftover]:
    run: list[int] = []
    for index in (place for place, is_claimed in enumerate(claimed) if not is_claimed):
        if run and (index > run[-1] + 1 or layout.is_new_cell(run[-1], index)):
            yield _join(Text(layout, run))
            run = []
        run.append(index)
    yield _join(Text(layout, run))


def _join(text: Text) -> Leftover:
    box = Box(left=text.left, top=text.top, right=text.right, bottom=text.bottom)
    return Leftover(text=text.text, page=text.page, box=box)
