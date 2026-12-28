"""Reads the title and what is above it: the shop, the seller beside it, and the buyer."""

from itertools import pairwise
from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.elopage.v0001 import labels
from deterministic_parser.schemas.invoice.elopage.v0001.frame import (
    LARGE,
    RIGHT,
    SMALL,
    TINY,
    USUAL,
    Block,
    Zone,
    follows,
)
from deterministic_parser.schemas.invoice.elopage.v0001.reader import has_label, runs_into_label, split_known

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from deterministic_parser.schema import Label, Text
    from deterministic_parser.schemas.invoice.elopage.v0001.frame import Frame
    from deterministic_parser.schemas.invoice.elopage.v0001.reader import Entry, Reader

TITLE = Zone((-5, 510), LARGE, (0, None))
SELLER = Zone((180, 510), USUAL, (None, RIGHT))
SELLER_WIDTH = 317.5
SHOP_LABEL = Zone((10, 180), TINY, (17.4, None))
SHOP = Zone((10, 180), SMALL, (17.4, None))
SHOP_WIDTH = 149
BUYER = Zone((-5, 510), USUAL, (0, None))
BUYER_WIDTH = 499.2
# From the top of one line to the top of the next.
SHORTEST_TO_TITLE = 21.5
LONGEST_TO_TITLE = 25
SHORTEST_TO_BUYER = 30
LONGEST_TO_BUYER = 500
SHORTEST_TO_SHOP = 6.5
LONGEST_TO_SHOP = 9


class Top(NamedTuple):
    """The title, and the lines above and below it."""

    above: Sequence[Text]
    title: Text | None
    below: Sequence[Text]


class Party(NamedTuple):
    """The seller or the buyer: its field, the labels that it can have, and the width in which its lines wrap."""

    name: str
    known: Sequence[Label]
    width: float


SELLER_PARTY = Party("seller", (labels.TAX_NUMBER, labels.VAT_ID), SELLER_WIDTH)
BUYER_PARTY = Party("buyer", (labels.VAT_ID,), BUYER_WIDTH)


def is_title(text: Text) -> bool:
    """Tells whether a text is a known title."""
    if labels.TITLE.is_known(text.text):
        return True
    return labels.CANCELLATION.is_known(text.text)


def split_top(frame: Frame, lines: Sequence[Text]) -> Top:
    """Splits the lines above the table at the title."""
    titles = frame.take(lines, TITLE)
    if len(titles) != 1:
        return Top(lines, None, ())
    title = titles[0]
    above = [line for line in lines if line.top < title.top]
    below = [line for line in lines if line.top > title.top]
    return Top(above, title, below)


def read_top(reader: Reader, top: Top) -> None:
    """Reads the title and everything above it."""
    if top.title is None:
        return
    # Another title among known labels means another kind of document, such as a quote.
    if reader.is_foreign or is_title(top.title):
        reader.document.data.read("title", top.title)
    frame = reader.frame
    buyer = _find_buyer(frame, top.above, top.title)
    end = buyer[0].top if buyer else top.title.top
    rest = [line for line in top.above if line.top < end]
    _read_shop(reader, rest)
    is_apart = True
    for block in frame.find_blocks(rest, SELLER)[:1]:
        _read_party(reader, block.lines, SELLER_PARTY)
        is_apart = frame.is_distance(block.last_top, end, SHORTEST_TO_BUYER, LONGEST_TO_BUYER)
    if buyer and is_apart:
        _read_party(reader, buyer, BUYER_PARTY)


def _find_buyer(frame: Frame, above: Iterable[Text], title: Text) -> list[Text]:
    """Finds the lines that end just above the title."""
    upwards: list[Text] = []
    for line in reversed(frame.take(above, BUYER)):
        if upwards:
            is_near = follows(line, upwards[-1])
        else:
            is_near = frame.is_distance(line.top, title.top, SHORTEST_TO_TITLE, LONGEST_TO_TITLE)
        if not is_near:
            break
        upwards.append(line)
    return list(reversed(upwards))


def _read_shop(reader: Reader, lines: Sequence[Text]) -> None:
    """Reads the shop for which the seller sells, below its small label."""
    frame = reader.frame
    small = frame.take(lines, SHOP_LABEL)
    shops = frame.find_blocks(lines, SHOP)
    if len(small) != 1 or len(shops) != 1:
        return
    label, shop = small[0], shops[0]
    is_below = frame.is_distance(label.top, shop.top, SHORTEST_TO_SHOP, LONGEST_TO_SHOP)
    if not is_below or not _is_whole(reader, shop, SHOP_WIDTH):
        return
    if reader.claim(label, labels.SHOP):
        reader.document.data.read("shop", *shop.lines)


def _read_party(reader: Reader, lines: Sequence[Text], party: Party) -> None:
    """Reads the name and the address, whose lines have no labels, and the tax numbers below them."""
    # The first line is the name, whatever it says.
    numbered = enumerate(lines[1:], start=1)
    starts = [place for place, line in numbered if _split_tax(line, party)]
    address = lines[: starts[0]] if starts else lines
    # A label inside a line means that something else stands beside it.
    clear = [line for line in address if not has_label(line, *labels.INLINE_LABELS)]
    reader.document.data.read(party.name, *clear)
    if reader.is_foreign and not starts:
        _warn_about_labels(reader, lines[0], party)
    waiting = list(party.known)
    for start, stop in pairwise((*starts, len(lines))):
        block = Block(lines[start:stop])
        if _is_whole(reader, block, party.width):
            _read_tax(reader, block, party, waiting)


def _is_whole(reader: Reader, block: Block, width: float) -> bool:
    """Tells whether the lines of a text belong together."""
    is_wrapped = reader.frame.is_wrapped(block, width)
    return is_wrapped and not runs_into_label(block, *labels.INLINE_LABELS)


def _warn_about_labels(reader: Reader, line: Text, party: Party) -> None:
    message = (
        "The labels of tax numbers are not known in this language, "
        f"so any such number is in the text of the {party.name}."
    )
    reader.document.warn("unknown_tax_labels", message, line.page)


def _split_tax(line: Text, party: Party) -> tuple[Label, Entry] | None:
    for label in party.known:
        entry = split_known(line, label)
        if entry:
            return label, entry
    return None


def _read_tax(reader: Reader, block: Block, party: Party, waiting: list[Label]) -> None:
    """Reads a tax number. Only the seller can have several VAT IDs."""
    first, *others = block.lines
    found = _split_tax(first, party)
    if found is None:
        return
    label, entry = found
    if label not in waiting or not (entry.rest or others):
        return
    reader.document.label(entry.label, label)
    data = reader.document.data
    if party is SELLER_PARTY and label is labels.VAT_ID:
        data.add_row("seller_vat_ids").read("vat_id", entry.rest, *others)
        return
    waiting.remove(label)
    name = "buyer_vat_id" if party is BUYER_PARTY else "seller_tax_number"
    data.read(name, entry.rest, *others)
