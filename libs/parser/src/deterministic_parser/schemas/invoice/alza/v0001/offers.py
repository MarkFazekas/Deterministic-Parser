"""Reads the services that the buyer can still order, which are no part of the invoice."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.alza.v0001 import labels
from deterministic_parser.schemas.invoice.alza.v0001.codes import parse_date, parse_price
from deterministic_parser.schemas.invoice.alza.v0001.frame import (
    LEFT,
    TITLE_OF_OFFERS,
    WIDE,
    follows,
    is_near,
    is_text_around,
    is_text_from,
    is_text_to,
)
from deterministic_parser.schemas.invoice.alza.v0001.messages import OFFERS_NOTE, OFFERS_TITLE
from deterministic_parser.schemas.invoice.alza.v0001.reader import has_label

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.alza.v0001.frame import Lines
    from deterministic_parser.schemas.invoice.alza.v0001.reader import Reader

PAGE_MIDDLE = 297.3
NOTE_MIDDLE = 296
TITLE_TOP = 19.9
TO_TITLE = (31.4, 31.4)
TO_HEADER = (15.1, 15.8)
ROW = (11.3, 12)
TO_NOTE = (17.2, 18)
HEADER_RIGHT = 578.1
NAME_LEFT = 18.4
PRICE_RIGHT = 487.4
DATE_RIGHT = 579.8
CELLS = 3
# The title, the header and an offer.
FEWEST_LINES = 3


class Offer(NamedTuple):
    """A row, and the heading above it if this is the first row below one."""

    heading: Text | None
    name: Text
    price: Text
    day: Text


def read_offers(reader: Reader, above: Text, lines: Lines) -> tuple[Text, Lines]:
    """Reads the offers if they are there, and returns the line above the next part and all lines from there on."""
    if len(lines) < FEWEST_LINES:
        return above, lines
    title, header, *others = lines
    count, offers = _find_offers(header, others)
    is_table = _starts_here(above, title) and _is_header(title, header)
    if not offers or not is_table or not _claim_header(reader, header):
        return above, lines
    reader.document.variable_text("offers_title", title)
    reader.check_messages([title], OFFERS_TITLE)
    _read_rows(reader, offers)
    return _read_note(reader, others[count - 1], others[count:])


def _read_note(reader: Reader, above: Text, lines: Lines) -> tuple[Text, Lines]:
    """Reads the note below the offers."""
    if not lines:
        return above, lines
    note, *rest = lines
    is_near_offers = follows(above, note, TO_NOTE)
    if not is_near_offers or not is_text_around(note, NOTE_MIDDLE, WIDE):
        return above, lines
    reader.document.variable_text("offers_note", note)
    reader.check_messages([note], OFFERS_NOTE)
    return note, rest


def _starts_here(above: Text, title: Text) -> bool:
    """Tells whether a line is the title of the offers, below a note or at the top of the next page."""
    is_in_place = follows(above, title, TO_TITLE)
    if title.page == above.page + 1:
        is_in_place = is_near(title.top, TITLE_TOP)
    return is_in_place and is_text_around(title, PAGE_MIDDLE, TITLE_OF_OFFERS)


def _is_header(title: Text, line: Text) -> bool:
    is_row = follows(title, line, TO_HEADER)
    if not is_row or len(line.cells) != 2:  # noqa: PLR2004 -- the name and the day
        return False
    offer, day = line.cells
    return is_text_from(offer, LEFT) and is_text_to(day, HEADER_RIGHT)


def _claim_header(reader: Reader, header: Text) -> bool:
    offer, day = header.cells
    has_offer = reader.claim(offer, labels.OFFER)
    has_day = reader.claim(day, labels.AVAILABLE_UNTIL)
    return has_offer and has_day


def _find_offers(header: Text, lines: Lines) -> tuple[int, list[Offer]]:
    """Finds the rows, and counts the lines up to the last one."""
    heading = None
    count = 0
    offers: list[Offer] = []
    for place, line in enumerate(_take_rows(header, lines), start=1):
        offer = _split_offer(line, heading)
        if offer:
            offers.append(offer)
            count = place
            heading = None
        elif heading or not _is_heading(line):
            break
        else:
            heading = line
    return count, offers


def _take_rows(header: Text, lines: Lines) -> Iterator[Text]:
    """Takes the lines that stand at the distance of rows."""
    above = header
    for line in lines:
        if not follows(above, line, ROW):
            return
        yield line
        above = line


def _is_heading(line: Text) -> bool:
    """Tells whether a line has the name of a product, whose offers stand below it."""
    is_name = is_text_from(line, LEFT) and line.text.endswith(":")
    return is_name and not has_label([line], labels.CLEAR_LABELS)


def _split_offer(line: Text, heading: Text | None) -> Offer | None:
    if len(line.cells) != CELLS:
        return None
    name, price, day = line.cells
    is_name = is_text_from(name, NAME_LEFT) and name.search(r"^- \S") is not None
    is_price = is_text_to(price, PRICE_RIGHT) and parse_price(price.text) is not None
    is_day = is_text_to(day, DATE_RIGHT) and parse_date(day.text) is not None
    return Offer(heading, name, price, day) if is_name and is_price and is_day else None


def _read_rows(reader: Reader, offers: list[Offer]) -> None:
    products = _repeat_products(offers)
    for offer, product in zip(offers, products, strict=True):
        fields = reader.document.data.add_row("offers")
        if offer.heading:
            fields.read("product", offer.heading, convert=_drop_colon)
        elif product:
            fields.derive("product", product)
        dash = offer.name.search("^-")
        if dash:
            reader.document.fixed_text(dash, "-")
            fields.read("name", offer.name.leave_out(dash))
        fields.read("price", offer.price, convert=parse_price)
        fields.read("available_until", offer.day, convert=parse_date)


def _drop_colon(text: str) -> str:
    return text.removesuffix(":")


def _repeat_products(offers: list[Offer]) -> Iterator[str]:
    """Names the product of each offer, which is printed only above the first one."""
    product = ""
    for offer in offers:
        if offer.heading:
            product = _drop_colon(offer.heading.text)
        yield product
