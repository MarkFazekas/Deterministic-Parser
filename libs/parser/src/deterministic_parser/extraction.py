"""Reads the raw content of a PDF. Only this module knows pdfplumber and the pdfminer.six below it."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from io import BytesIO

import pdfplumber
from pdfminer import settings
from pdfminer.pdfdocument import PDFEncryptionError
from pdfminer.pdftypes import stream_value
from pdfplumber.utils.exceptions import PdfminerException

from deterministic_parser.result import UnreadableReason


class ExtractionError(Exception):
    """The PDF cannot be read."""

    def __init__(self, reason: UnreadableReason) -> None:
        """Keeps the reason for the result."""
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Page:
    """The content of one page."""

    characters: tuple[str, ...]


@dataclass(frozen=True)
class Document:
    """The content of a PDF."""

    pages: tuple[Page, ...]

    @property
    def has_text(self) -> bool:
        """Tells whether any page has a character other than whitespace."""
        return any(character.strip() for page in self.pages for character in page.characters)


def extract(pdf: bytes, max_pages: int) -> Document:
    """Reads a PDF once, character by character."""
    try:
        return _read(pdf, max_pages)
    except ExtractionError:
        raise
    # A broken file makes pdfminer.six raise anything, such as a KeyError.
    except Exception as error:
        raise ExtractionError(_explain(error)) from error


def _explain(error: Exception) -> UnreadableReason:
    # pdfplumber wraps the original error.
    cause = error.args[0] if isinstance(error, PdfminerException) else error
    return UnreadableReason.ENCRYPTED if isinstance(cause, PDFEncryptionError) else UnreadableReason.DAMAGED


def _read(pdf: bytes, max_pages: int) -> Document:
    with pdfplumber.open(BytesIO(pdf)) as document:
        with _strict():
            pages = document.pages
        if not pages:
            raise ExtractionError(UnreadableReason.DAMAGED)
        if len(pages) > max_pages:
            raise ExtractionError(UnreadableReason.TOO_MANY_PAGES)
        return Document(tuple(_read_page(page) for page in pages))


def _read_page(page: pdfplumber.page.Page) -> Page:
    with _strict():
        # The stream keeps what it decoded, so this costs nothing.
        for stream in page.page_obj.contents:
            stream_value(stream).get_data()
    return Page(tuple(char["text"] for char in page.chars))


@contextmanager
def _strict() -> Iterator[None]:
    """Makes pdfminer.six raise an error where it would silently leave out a lost page or damaged content.

    It is not strict all the time, because it would then refuse harmless flaws that many producers leave.
    """
    settings.STRICT = True
    try:
        yield
    finally:
        settings.STRICT = False
