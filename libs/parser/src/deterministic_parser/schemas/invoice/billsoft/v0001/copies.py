"""Puts the pages in order, and compares the copies of the document with each other.

A file holds the same document several times. The first copy is read, and each other one must have the same texts at the
same places. A page belongs to the copy whose number it prints, and "1 / 2" counts the pages of one copy. So a second page
is never taken for a new copy.
"""

from collections import defaultdict
from itertools import product
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.billsoft.v0001.frame import is_same
from deterministic_parser.schemas.invoice.billsoft.v0001.labels import (
    CERTIFIED,
    FIRST_COPY,
    OTHER_COPY,
    OTHER_LABELS,
)
from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import Place

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.billsoft.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.billsoft.v0001.sheet import Sheet

    # The pages of a copy by their numbers.
    Pages = Mapping[int, Sheet]
    # The texts that only the second page has, and those that only the first one has.
    Differences = tuple[Sequence[Text], Sequence[Text]]

# Every copy says in a sentence that it is certified, so in an unknown language that needs no warning. A few words can
# be a stamp.
SHORTEST_NOTE = 4


class Copies(NamedTuple):
    """The pages by their copies and numbers. A page that is there twice, or has no clear place, is left out."""

    by_number: Mapping[int, Pages]
    # Whether each copy in the file has all its pages, and all of them stand in the usual order.
    is_whole: bool
    # What each page in the file prints about itself, if it has all parts of the layout.
    places: Sequence[Place | None]

    @property
    def first(self) -> Sequence[Sheet]:
        """The pages of the copy that is read, which is the first one unless that is missing."""
        pages = self.by_number[min(self.by_number)]
        return [pages[number] for number in sorted(pages)]

    @property
    def others(self) -> Sequence[Sheet]:
        """The pages of the other copies."""
        first = min(self.by_number)
        return [sheet for sheet in self.list_sheets() if sheet.place.copy != first]

    def list_sheets(self) -> Iterator[Sheet]:
        """Lists the pages of all copies."""
        for number in sorted(self.by_number):
            yield from self.by_number[number].values()

    def list_labels(self) -> Iterator[Text]:
        """Lists the texts that are not the same in all copies."""
        for sheet in self.list_sheets():
            yield sheet.foot.copy
            if sheet.copy_note:
                yield sheet.copy_note


def arrange(sheets: Sequence[Sheet | None]) -> Copies:
    """Finds out which page belongs to which copy."""
    by_number: defaultdict[int, dict[int, Sheet]] = defaultdict(dict)
    places = [sheet.place if sheet else None for sheet in sheets]
    for sheet in filter(None, sheets):
        by_number[sheet.place.copy].setdefault(sheet.place.page, sheet)
    first = next(filter(None, places), None)
    if first is None:
        return Copies(by_number, is_whole=False, places=places)
    usual = list(_list_places(first, sorted(by_number)))
    return Copies(by_number, is_whole=places == usual, places=places)


def _list_places(first: Place, copies: Iterable[int]) -> Iterator[Place]:
    """Lists the places of all pages in the usual order."""
    for copy, page in product(copies, range(first.page_count)):
        yield Place(copy, first.copy_count, page + 1, first.page_count)


def read_copies(claims: Claims, copies: Copies) -> None:
    """Reads what tells the copies apart, and claims every text that is only a repetition of another page."""
    first, *later = copies.first
    if copies.is_whole:
        for sheet in (first, *later, *copies.others):
            claims.document.fixed_text(sheet.foot.page_number, sheet.foot.page_number.text)
    count = _claim_copy(claims, first)
    if count:
        claims.document.data.read("copy_count", count, convert=int)
    _read_notes(claims, copies)
    for sheet in later:
        _claim_repeated(claims.document, first.list_repeated(), sheet.list_repeated())
    _compare_copies(claims, copies)
    if copies.is_whole:
        _warn_about_missing(claims.document, first, copies)
    else:
        _warn_about_pages(claims.document, copies.places)


def _claim_copy(claims: Claims, sheet: Sheet) -> Text | None:
    """Claims the text with the number of the copy, but not the number of the copies, which it returns."""
    printed = sheet.foot.copy
    number = printed.search("[0-9]+") or printed
    rest = printed.leave_out(number)
    count = rest.search("[0-9]+") or rest
    label = FIRST_COPY if sheet.place.copy == 1 else OTHER_COPY
    if not claims.label(rest.leave_out(count), label):
        return None
    claims.document.fixed_text(number, number.text)
    return count


def _read_notes(claims: Claims, copies: Copies) -> None:
    """Reads the line below the title, which all copies but the first one have.

    On the first copy it would say something else, such as that the document is cancelled, so there it is a leftover.
    """
    sheets = [sheet for sheet in copies.list_sheets() if sheet.place.copy > 1]
    notes = [sheet.copy_note for sheet in sheets if sheet.copy_note]
    if len(notes) < len(sheets):
        claims.document.warn(
            "part_missing", "A copy does not have the line below its title that says that it is certified."
        )
    if not notes or not _is_note(notes[0]):
        return
    note, *repeated = notes
    claims.document.data.read("copy_note", note)
    is_short = len(note.text.split()) < SHORTEST_NOTE
    is_expected = claims.is_foreign or CERTIFIED.is_known(note.text)
    if is_short or not is_expected:
        claims.warn_about_sentence(note)
    else:
        claims.warn_about_stamp(note)
    for other in repeated:
        claims.document.fixed_text(other, note.text)


def _is_note(note: Text) -> bool:
    others = [label for label in OTHER_LABELS if label != CERTIFIED]
    is_label = any(label.resembles(note.text) for label in others)
    return not is_label and note.search("[0-9:]") is None


def _compare_copies(claims: Claims, copies: Copies) -> None:
    """Compares each page of the other copies with the same page of the first one.

    If they differ, nobody can tell which one is right. Then the text that differs stays a leftover, and so does the
    number of the copy, because a text can also be missing.
    """
    originals = {sheet.place.page: sheet for sheet in copies.first}
    for sheet in copies.others:
        original = originals.get(sheet.place.page)
        if original:
            _compare_pages(claims, original, sheet)


def _compare_pages(claims: Claims, original: Sheet, sheet: Sheet) -> None:
    printed, repeated = original.list_compared(), sheet.list_compared()
    different, missing = _claim_repeated(claims.document, printed, repeated)
    if different or missing:
        place = sheet.place
        message = (
            f"Page {place.page} of copy {place.copy} is not the same as that of copy {original.place.copy}: "
            f"it has {_quote(different)} instead of {_quote(missing)}."
        )
        claims.document.warn("copies_differ", message, sheet.page.page)
        return
    count = _claim_copy(claims, sheet)
    if count:
        claims.document.fixed_text(count, count.text)


def _quote(cells: Sequence[Text]) -> str:
    """Names texts in a message."""
    return ", ".join(f'"{cell.text}"' for cell in cells) or "nothing"


def _claim_repeated(document: Document, printed: Iterable[Text], repeated: Iterable[Text]) -> Differences:
    """Claims each text that another page has at the same place, and returns those that only one of the pages has."""
    waiting: defaultdict[str, list[Text]] = defaultdict(list)
    for cell in printed:
        waiting[cell.text].append(cell)
    different = []
    for cell in repeated:
        others = waiting[cell.text]
        same = next((other for other in others if _is_same_place(cell, other)), None)
        if same and document.fixed_text(cell, cell.text):
            others.remove(same)
        else:
            different.append(cell)
    missing = [text for texts in waiting.values() for text in texts]
    return different, missing


def _is_same_place(cell: Text, other: Text) -> bool:
    here, there = cell.box, other.box
    is_beside = is_same(here.left, there.left)
    is_level = is_same(here.top, there.top)
    return is_beside and is_level and is_same(here.right, there.right)


def _name_page(place: Place | None) -> str:
    return f"copy {place.copy} page {place.page}" if place else "a page that is not clear"


def _warn_about_pages(document: Document, places: Iterable[Place | None]) -> None:
    """Names all pages, because a page that is missing, doubled or swapped leaves many texts over."""
    listed = ", ".join(map(_name_page, places))
    problem = "Pages are missing, doubled, not in their usual order or without all parts of the layout."
    message = f"{problem} In the file they are: {listed}."
    document.warn("pages_doubtful", message)


def _warn_about_missing(document: Document, first: Sheet, copies: Copies) -> None:
    """Warns if the file has fewer copies than it says. The one that is there is a whole document."""
    count = first.place.copy_count
    found = sorted(copies.by_number)
    if len(found) < count:
        numbers = ", ".join(map(str, found))
        document.warn(
            "part_missing", f"The document says that it has {count} copies, but the file only has these: {numbers}."
        )
