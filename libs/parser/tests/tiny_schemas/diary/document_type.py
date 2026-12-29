"""Diaries of the tests."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from deterministic_parser.schema import DocumentType
from pydantic import BaseModel

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


class Entry(BaseModel):
    """A day with an entry."""

    day: date | None = None


class Diary(BaseModel):
    """What every diary has."""

    entries: tuple[Entry, ...] = ()


def check(first_page: Text) -> bool:
    """Looks for the title."""
    return first_page.find_words("Diary") is not None


DOCUMENT_TYPE = DocumentType(model=Diary, check=check)
