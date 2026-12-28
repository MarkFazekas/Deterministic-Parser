"""Reads the title with the brand beside it, and the lines with numbers, dates and the fields of the seller."""

from itertools import product
from typing import TYPE_CHECKING

from deterministic_parser.schema import SchemaError
from deterministic_parser.schemas.free_text import warn_about_labels
from deterministic_parser.schemas.invoice.stripe.v0001.frame import LARGE, squash
from deterministic_parser.schemas.invoice.stripe.v0001.labelled_lines import starts_with_label, warn_about
from deterministic_parser.schemas.invoice.stripe.v0001.labels import FORMS, KINDS, NUMBERS, TITLE
from deterministic_parser.schemas.invoice.stripe.v0001.pairs import PairReader, find_start

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.stripe.v0001.frame import Frame, Top
    from deterministic_parser.schemas.invoice.stripe.v0001.labels import Kind, NamedLabel
    from deterministic_parser.schemas.invoice.stripe.v0001.pairs import Pair

    # What the document says, by the names of the fields.
    Printed = dict[str, str]

# In units of the usual font size.
TITLE_DISTANCES = (4.09, 4.34)
# The left part of the page ends here, and the brand starts here if it needs several lines.
NUMBERS_END = 26.67
BRAND_START = 28
BRAND_LINE = 2.58
# From the last line of the numbers to the parties. Only a brand with several lines can move them further down.
NEAREST_PARTIES = 2.97


def read_title(document: Document, top: Top) -> Kind:
    """Reads the title, which says of which kind the document is."""
    for kind in KINDS:
        if top.title.text == kind.title:
            document.label(top.title, TITLE)
            document.data.derive("kind", kind.name)
            return kind
    message = "The title is not known"
    raise SchemaError(message)


def read_brand(document: Document, top: Top, area: Text) -> str:
    """Reads the large name at the right edge, and returns it without gaps."""
    frame = top.frame
    beside = area.within(left=frame.place(BRAND_START - 1))
    lines = [line for line in beside.lines if frame.has_size(line, LARGE)]
    if not lines or not _is_brand(frame, top.title, lines):
        return ""
    document.data.read("brand", beside.pick(lines))
    return squash("".join(line.text for line in lines))


def read_numbers(document: Document, top: Top, area: Text, below: Text, kind: Kind) -> Printed:
    """Reads the lines with labels: the known ones in their order, and then those of the seller.

    `below` is the first line of the next block. Returns what is printed, by the names of the fields.
    """
    reader = _NumberReader(document, kind)
    for pair in _find_pairs(top, area, below, kind):
        reader.read(pair)
    return reader.printed


class _NumberReader:
    """Reads one line after another, and remembers which labels can still come."""

    def __init__(self, document: Document, kind: Kind) -> None:
        self.printed: Printed = {}
        self._document = document
        self._waiting = tuple(kind.numbers)

    def read(self, pair: Pair) -> None:
        """Reads a line, if it is certain what it is."""
        # Nobody can tell where a text ends that has the wording of a label in it.
        pairs = product(pair.text, NUMBERS)
        if any(_has_words(*pair) for pair in pairs):
            return
        known = [named for named in self._waiting if _has_label(pair, named)]
        if known:
            self._read_number(pair, known[0])
        elif not self._is_misplaced(pair):
            # The fields of the seller come last.
            self._waiting = ()
            row = self._document.data.add_row("custom_fields")
            row.read("name", *pair.label)
            row.read("text", *pair.text)
            warn_about(self._document, filter(starts_with_label, pair.label[:1]))
            warn_about_labels(self._document, pair.text)

    def _read_number(self, pair: Pair, named: NamedLabel) -> None:
        name, label = named
        place = self._waiting.index(named)
        self._waiting = self._waiting[place + 1 :]
        self._document.label(pair.label[0], label)
        texts = [line.text for line in pair.text]
        form = FORMS[name]
        if self._document.data.read(name, *pair.text, convert=form):
            self.printed[name] = "".join(texts)

    def _is_misplaced(self, pair: Pair) -> bool:
        """Tells whether the line has a label of the layout that is not read yet, so that it is no field of the seller."""
        wording = "".join(line.text for line in pair.label)
        named = [name for name, label in NUMBERS if label.resembles(wording)]
        return bool(named) and named[0] not in self.printed


def _find_pairs(top: Top, area: Text, below: Text, kind: Kind) -> list[Pair]:
    """Finds the lines between the title and the next block, if they are where they have to be."""
    frame = top.frame
    end = frame.place(NUMBERS_END)
    lines = area.within(top=top.title.bottom, right=end).lines
    start = find_start(lines, (label for _, label in kind.numbers))
    if start is None:
        return []
    first, last = lines[0], lines[-1]
    is_near = frame.follows(top.title, first, *TITLE_DISTANCES)
    if not is_near or frame.measure(last, below) < NEAREST_PARTIES:
        return []
    return PairReader(frame, start, end).group(lines)


def _has_words(line: Text, named: NamedLabel) -> bool:
    _, label = named
    return line.find_words(label, any_case=True) is not None


def _has_label(pair: Pair, named: NamedLabel) -> bool:
    _, label = named
    first, *others = pair.label
    return not others and label.is_known(first.text)


def _is_brand(frame: Frame, title: Text, lines: Sequence[Text]) -> bool:
    """Tells whether the lines are one name: a single line ends at the right edge, and more of them start together."""
    first, *others = lines
    is_beside = frame.follows(title, first, 0)
    if not is_beside or not frame.is_block(lines, BRAND_LINE):
        return False
    if not others and frame.is_same(first.right, frame.right):
        return frame.is_single(first, LARGE)
    return all(frame.is_text(line, LARGE, BRAND_START) for line in lines)
