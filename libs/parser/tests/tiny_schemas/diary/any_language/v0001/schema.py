"""Reads a list of dates in any language, one on each line below the title.

The title may name the order of the day, the month and the year, such as "Diary dMy". The line "Printed on" at the end
has another date of the same document.
"""

from functools import partial
from typing import TYPE_CHECKING

from deterministic_parser.schema import Schema
from deterministic_parser.schemas.named_dates import ANY_ORDER, Order, parse_named_date

from tiny_schemas.diary.document_type import Diary

if TYPE_CHECKING:
    from deterministic_parser.schema import Document

PRINTED_ON = "Printed on"


def read(document: Document) -> None:
    """Reads the dates."""
    lines = [line for page in document.pages for line in page.lines]
    title = lines.pop(0)
    document.fixed_text(title, title.text)
    _, *names = title.text.split()
    orders = tuple(map(Order, names)) or ANY_ORDER
    beside = ""
    printed_on = lines[-1].find_words(PRINTED_ON)
    if printed_on:
        other = lines.pop().within(left=printed_on.right)
        beside = other.text
        document.fixed_text(printed_on, PRINTED_ON)
        document.variable_text("printed_on", other)
    parse = partial(parse_named_date, orders=orders, beside=beside)
    for line in lines:
        row = document.data.add_row("entries")
        row.read("day", line, convert=parse)


SCHEMA = Schema(model=Diary, read=read)
