"""Finds out by the places what each line between the title and the items is, in a language that the schema does not know.

Nothing tells which line is missing, so each block must have all lines that the originals have, with values in the usual form.
"""

import re
from itertools import batched, pairwise
from typing import TYPE_CHECKING

from deterministic_parser.schemas.iban import is_valid_iban
from deterministic_parser.schemas.invoice.postal_services.v0001 import values
from deterministic_parser.schemas.invoice.postal_services.v0001.columns import follow_each_other
from deterministic_parser.schemas.invoice.postal_services.v0001.sections import (
    ADDRESS_LABELS,
    BUYER_LABELS,
    DETAIL_LABELS,
    INLINE_LABELS,
    SELLER_LABELS,
    Head,
    Section,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.postal_services.v0001.columns import Blocks, Row
    from deterministic_parser.schemas.invoice.postal_services.v0001.sections import Labels, Sections

    type Form = Callable[[str], object | None]

# The lines below the address of the seller, and those below the one of the buyer.
SELLER_END = 10
BUYER_END = 3
# The words of a label, which never have a digit.
TITLE = "^[^0-9:]+:"
COMPANY_FORM = re.compile(values.COMPANY_FORM).fullmatch
SELLER_FORMS: Sequence[Form] = (
    values.parse_name,
    re.compile(values.DOMESTIC_ACCOUNT).fullmatch,
    values.parse_swift,
    lambda text: is_valid_iban(text) or None,
    COMPANY_FORM,
    COMPANY_FORM,
    re.compile(values.EU_FORM).fullmatch,
)
DETAIL_FORMS: Sequence[Form] = (
    *(values.parse_date, values.parse_date, values.parse_date, values.parse_method, values.parse_currency),
    *(values.parse_code, values.parse_code, values.parse_code, values.parse_code),
)
BUYER_FORMS: Sequence[Form] = (
    *(values.parse_name, values.parse_name, values.parse_name),
    re.compile(values.DIGITS).fullmatch,
    COMPANY_FORM,
)


def read_places(blocks: Blocks) -> Head:
    """Finds the sections of all three blocks."""
    return Head(
        _name(SELLER_LABELS, SELLER_FORMS, _split_seller(blocks.seller)),
        _name(DETAIL_LABELS, DETAIL_FORMS, _join_details(blocks.details)),
        _name(BUYER_LABELS, BUYER_FORMS, _split_buyer(blocks.buyer)),
    )


def _name(known: Labels, forms: Sequence[Form], sections: Sequence[Section]) -> Sections:
    """Gives the labels to the sections if none is missing, and each has a label and a value in the right form."""
    if len(sections) != len(known):
        return {}
    are_right = all(map(_is_right, sections, forms, strict=True))
    return dict(zip(known, sections, strict=True)) if are_right else {}


def _is_right(section: Section, form: Form) -> bool:
    printed = "\n".join(line.text for line in section.lines)
    has_title = re.fullmatch(TITLE, section.title.text) is not None
    return has_title and form(printed) is not None


def _split_seller(rows: Sequence[Row]) -> Sequence[Section]:
    """Counts from the end, because a name or an address can have more lines."""
    texts = _list_texts(rows)
    if len(texts) <= SELLER_END + 1:
        return ()
    account, account_number, *others = texts[-SELLER_END:]
    inline = others[: len(INLINE_LABELS)]
    below = batched(others[len(INLINE_LABELS) :], 2, strict=True)
    return [
        _make_address(texts[:-SELLER_END]),
        Section(account, [account_number]),
        *map(_split_line, inline),
        *(Section(label, [number]) for label, number in below),
    ]


def _split_line(line: Text) -> Section:
    title = line.search(TITLE)
    if title is None:
        return Section(line, [])
    return Section(title, [line.leave_out(title)])


def _join_details(rows: Sequence[Row]) -> Sequence[Section]:
    """Puts a value together that goes on at the next line, which has no label."""
    sections: list[Section] = []
    for row in rows:
        lines = [row.second] if row.second else []
        if row.first:
            sections.append(Section(row.first, lines))
        elif sections:
            title, before = sections.pop()
            sections.append(Section(title, [*before, *lines]))
    return sections


def _split_buyer(rows: Sequence[Row]) -> Sequence[Section]:
    """Tells the addresses by the gaps between them. Right below the last one are the code and the tax number."""
    blocks = list(_split_at_gaps(rows))
    if len(blocks) != len(ADDRESS_LABELS):
        return ()
    *addresses, last = blocks
    addresses.append(last[:-BUYER_END])
    end = last[-BUYER_END:]
    code, *tax_number = _list_texts(end)
    # Only the code has a value beside its label.
    beside = [row.second for row in end[:1] if row.second]
    others = [row.second for row in rows if row.second]
    if not all(addresses) or not beside or len(others) > 1:
        return ()
    return [
        *(_make_address(_list_texts(rows)) for rows in addresses),
        Section(code, beside),
        _make_address(tax_number),
    ]


def _list_texts(rows: Sequence[Row]) -> list[Text]:
    return [row.first for row in rows if row.first]


def _make_address(texts: Sequence[Text]) -> Section:
    title, *lines = texts
    return Section(title, lines)


def _split_at_gaps(rows: Sequence[Row]) -> Iterator[Sequence[Row]]:
    start = 0
    for index, pair in enumerate(pairwise(rows), start=1):
        if not follow_each_other(pair):
            yield rows[start:index]
            start = index
    if rows:
        yield rows[start:]
