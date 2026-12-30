"""Remembers what a candidate has read and which characters it has accounted for."""

from typing import TYPE_CHECKING

from deterministic_parser.extraction import FilledField
from deterministic_parser.layout import PageLayout
from deterministic_parser.result import FormField, Leftover, ParseWarning, VariableText
from deterministic_parser.text import SchemaError, Text
from deterministic_parser.wording import split_where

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
        self._readable: dict[int, Sequence[int]] = {}

    def lay_out(self, index: int) -> PageLayout:
        """Puts one page in reading order."""
        if index not in self._pages:
            page = self.extracted.pages[index]
            self._pages[index] = PageLayout(page.number, page.height, page.characters)
        return self._pages[index]

    def select_page(self, index: int) -> Text:
        """Returns the text of one page that can be read; texts that are printed over each other stay leftovers."""
        if index not in self._readable:
            self._readable[index] = self.lay_out(index).list_readable()
        return Text(self.lay_out(index), self._readable[index])


class Progress:
    """What one candidate has read so far. It stays when the candidate fails."""

    def __init__(self, document: LaidOutDocument) -> None:
        """Starts with nothing."""
        self.fields: dict[str, object] = {}
        self.variable_texts: list[VariableText] = []
        self.warnings: list[ParseWarning] = []
        # The numbers of the pages whose invisible text the schema knows.
        self.known_invisible: set[int] = set()
        # It stays even if the schema catches the error.
        self.double_claim: str | None = None
        self._document = document
        pages = document.extracted.pages
        self._is_claimed = [bytearray(len(page.characters)) for page in pages]
        self._claimed_fields: set[FilledField] = set()

    def claim(self, parts: Sequence[Claimable]) -> None:
        """Accounts for all characters of the parts, or for none if one of them is claimed already."""
        for number, part in enumerate(parts):
            if self._has_claims(part):
                self._release(parts[:number])
                self.double_claim = f'"{part.text}" on page {part.page} has characters that are claimed already'
                raise SchemaError(self.double_claim)
            self._mark(part, is_claimed=True)

    def count_leftovers(self) -> int:
        """Counts the characters that are not accounted for."""
        unclaimed = sum(claimed.count(0) for claimed in self._is_claimed)
        unclaimable = [leftover.text for page in self._document.extracted.pages for leftover in page.unclaimable]
        # A character without a value, such as "(cid:3)", counts with the length of its description.
        words = "".join(unclaimable).split()
        return unclaimed + sum(map(len, words))

    def list_leftovers(self) -> tuple[Leftover, ...]:
        """Lists the characters that are not accounted for; neighbours are together."""
        leftovers: list[Leftover] = []
        for number, page in enumerate(self._document.extracted.pages):
            claimed = self._is_claimed[number]
            if not all(claimed):
                leftovers.extend(_describe(self._document.lay_out(number), claimed))
            leftovers.extend(page.unclaimable)
        return tuple(leftovers)

    def list_form_fields(self) -> tuple[FormField, ...]:
        """Lists the filled form fields that are not accounted for."""
        filled = self._document.extracted.form_fields
        return tuple(field.as_result() for field in filled if field not in self._claimed_fields)

    def _has_claims(self, part: Claimable) -> bool:
        if isinstance(part, FilledField):
            return part in self._claimed_fields
        claimed = self._is_claimed[part.page - 1]
        return any(claimed[index] for index in part.indexes)

    def _release(self, parts: Sequence[Claimable]) -> None:
        for part in parts:
            self._mark(part, is_claimed=False)

    def _mark(self, part: Claimable, *, is_claimed: bool) -> None:
        if isinstance(part, Text):
            claimed = self._is_claimed[part.page - 1]
            for index in part.indexes:
                claimed[index] = is_claimed
        elif is_claimed:
            self._claimed_fields.add(part)
        else:
            self._claimed_fields.remove(part)


def _describe(layout: PageLayout, claimed: bytearray) -> Iterator[Leftover]:
    unclaimed = [index for index, is_claimed in enumerate(claimed) if not is_claimed]

    def is_apart(before: int, after: int) -> bool:  # noqa: WPS430 -- it needs the layout
        return after > before + 1 or layout.is_new_cell(before, after)

    for run in split_where(is_apart, unclaimed):
        text = Text(layout, unclaimed[run.start : run.stop])
        yield Leftover(text=text.text, page=text.page, box=text.box)
