"""Reads the date of the transaction with its time, such as `09 March 2027 at 2:05:09 PM PST`."""

from typing import TYPE_CHECKING, NamedTuple

from deterministic_parser.schemas.invoice.transaction_details import blocks, labels
from deterministic_parser.schemas.invoice.transaction_details.dates import parse_full_date, parse_time, parse_zone
from deterministic_parser.schemas.invoice.transaction_details.grid import are_at_place

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.transaction_details.frame import Lines
    from deterministic_parser.schemas.invoice.transaction_details.grid import Field
    from deterministic_parser.schemas.invoice.transaction_details.parts import Sheet

LINK = "at"
# How many words the day has, and those up to the time zone.
DAY_WORDS = 3
MOMENT_WORDS = 6


class _Moment(NamedTuple):
    """The parts of a moment, of which each can go on at the next line."""

    day: Lines
    link: Lines
    clock: Lines
    zone: Lines


def read_moment(sheet: Sheet, field: Field) -> None:
    """Reads the date, the time and the time zone. A line can end between any two of their words."""
    frame = sheet.frame
    forms = frame.design.fields
    is_text = blocks.are_full(frame, field.lines, field.width)
    if not is_text or not are_at_place(frame, field, forms.usual):
        return
    moment = _split_moment(field.lines)
    if not _is_moment(moment, needs_zone=forms.needs_zone):
        return
    document = sheet.document
    document.label(field.wording, labels.DATE)
    document.fixed_text(moment.link[0], LINK)
    document.data.read("transaction_date", *moment.day, convert=parse_full_date)
    document.data.read("transaction_time", *moment.clock, convert=parse_time)
    document.data.read("time_zone", *moment.zone)


def _split_moment(lines: Lines) -> _Moment:
    words = [word for line in lines for word in _split_words(line)]
    return _Moment(
        day=_pick(lines, words[:DAY_WORDS]),
        link=words[DAY_WORDS : DAY_WORDS + 1],
        clock=_pick(lines, words[DAY_WORDS + 1 : MOMENT_WORDS]),
        zone=_pick(lines, words[MOMENT_WORDS:]),
    )


def _is_moment(moment: _Moment, *, needs_zone: bool) -> bool:
    day, link, clock, zone = map(_join, moment)
    is_zone = parse_zone(zone) is not None if zone else not needs_zone
    are_known = parse_full_date(day) is not None and parse_time(clock) is not None
    return are_known and link == LINK and is_zone


def _split_words(line: Text) -> Iterator[Text]:
    rest = line
    while word := rest.search(r"^\S+"):
        yield word
        rest = rest.leave_out(word)


def _pick(lines: Lines, words: Lines) -> Lines:
    """Puts the words together that stand on the same line."""
    picked = [line.pick(words) for line in lines]
    return list(filter(None, picked))


def _join(texts: Lines) -> str:
    return " ".join(text.text for text in texts)
