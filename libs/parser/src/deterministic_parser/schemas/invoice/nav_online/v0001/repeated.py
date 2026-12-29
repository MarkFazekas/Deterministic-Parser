"""Reads what is on every page: the last line, and on the later pages the title and the numbers of the first one."""

from typing import TYPE_CHECKING

from deterministic_parser.schemas.invoice.nav_online.v0001.claims import split_field
from deterministic_parser.schemas.invoice.nav_online.v0001.labels import PAGE_NUMBER, PROGRAM

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text
    from deterministic_parser.schemas.invoice.nav_online.v0001.claims import Claims
    from deterministic_parser.schemas.invoice.nav_online.v0001.sheet import Sheet


def read_repeated(claims: Claims, sheets: Sequence[Sheet]) -> None:
    """Reads the repeated lines of all pages."""
    first, *others = sheets
    for later in others:
        _claim_same(claims, first.top, later.top)
    for number, sheet in enumerate(sheets, start=1):
        # A page that is missing or at another place has a wrong number.
        _read_page_number(claims, sheet.page_number, f"{number}/{len(sheets)}")
    if first.program:
        _read_program(claims, first.program, [other.program for other in others])


def _claim_same(claims: Claims, lines: Sequence[Text], repeated: Sequence[Text]) -> None:
    """Claims the lines of a later page if they are those of the first one."""
    wordings = [line.text for line in lines]
    if wordings == [line.text for line in repeated]:
        for line in repeated:
            claims.document.fixed_text(line, line.text)


def _read_page_number(claims: Claims, printed: Text | None, expected: str) -> None:
    field = split_field(printed) if printed else None
    if field is None or field.rest.text != expected:
        return
    if claims.label(field.label, PAGE_NUMBER):
        claims.document.fixed_text(field.rest, expected)


def _read_program(claims: Claims, program: Text, repeated: Sequence[Text | None]) -> None:
    field = split_field(program)
    if field is None or not claims.label(field.label, PROGRAM):
        return
    claims.document.variable_text("program", field.rest)
    for other in repeated:
        if other:
            claims.document.fixed_text(other, program.text)
