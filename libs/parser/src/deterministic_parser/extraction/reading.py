"""Opens a PDF and reads its pages."""

from contextlib import contextmanager
from io import BytesIO
from typing import TYPE_CHECKING

import pdfplumber
from pdfminer import lzw, settings
from pdfminer import pdftypes as pdf_objects
from pdfminer.pdfdocument import PDFEncryptionError
from pdfminer.pdfexceptions import PDFException
from pdfminer.psparser import literal_name
from pdfplumber.utils.exceptions import PdfminerException

from deterministic_parser.extraction.content import PageContent
from deterministic_parser.extraction.extras import read_annotations, read_field, walk_fields
from deterministic_parser.extraction.geometry import find_frame
from deterministic_parser.extraction.records import ExtractedDocument, ExtractedPage, FilledField
from deterministic_parser.extraction.visibility import PagePictures
from deterministic_parser.result import Leftover, UnreadableReason

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.extraction.extras import Annotation


class ExtractionError(Exception):
    """The PDF cannot be read."""

    def __init__(self, reason: UnreadableReason) -> None:
        """Keeps the reason for the result."""
        super().__init__(reason)
        self.reason = reason


def extract(pdf: bytes, max_pages: int) -> ExtractedDocument:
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
    if isinstance(cause, MemoryError):
        return UnreadableReason.TOO_MUCH_MEMORY
    return UnreadableReason.ENCRYPTED if isinstance(cause, PDFEncryptionError) else UnreadableReason.DAMAGED


def _read(pdf: bytes, max_pages: int) -> ExtractedDocument:
    with pdfplumber.open(BytesIO(pdf)) as document:
        with _strict():
            pages = document.pages
        if not pages:
            raise ExtractionError(UnreadableReason.DAMAGED)
        if len(pages) > max_pages:
            raise ExtractionError(UnreadableReason.TOO_MANY_PAGES)
        with _strict():
            _check_pages(pages)
        return _DocumentReader(document, PagePictures(pdf)).read()


class _DocumentReader:
    """Reads the pages one after another."""

    def __init__(self, document: pdfplumber.PDF, pictures: PagePictures) -> None:
        self._document = document
        self._pictures = pictures
        self._fields: dict[object, FilledField] = {}

    def read(self) -> ExtractedDocument:
        """Reads everything."""
        pages = tuple(self._read_page(page) for page in self._document.pages)
        for entries in walk_fields(self._document.doc.catalog.get("AcroForm", {})):
            # A field that a page shows is known by now, and one that is hidden is not visible.
            if entries.get("Rect") is None:
                self._add_field(read_field(entries))
        return ExtractedDocument(pages, tuple(self._fields.values()))

    def _add_field(self, filled: FilledField | None) -> None:
        if filled is not None:
            # A field may be shown several times, with the same content.
            place = None if filled.name else (filled.page, filled.box)
            self._fields.setdefault((filled.name, filled.text, place), filled)

    def _read_page(self, page: pdfplumber.page.Page) -> ExtractedPage:
        number, frame = page.page_number, find_frame(page.page_obj)
        content = PageContent(page.layout, frame, self._pictures)
        pattern_texts = getattr(page.layout, "pattern_texts", ())
        # Its objects take far more memory than the characters.
        page.close()
        annotations = [*read_annotations(page.page_obj.annots, number, frame)]
        characters, undecodable = content.split_characters(number)
        patterns = [Leftover(text=text, page=number, box=frame.box) for text in pattern_texts if text]
        return ExtractedPage(
            number=number,
            characters=characters,
            undecodable=undecodable,
            outside_content=(*patterns, *self._read_annotations(annotations)),
            invisible_count=content.invisible_count,
            images=content.list_images(number),
            links=tuple(annotation.read_link() for annotation in annotations if annotation.kind == "Link"),
        )

    def _read_annotations(self, annotations: list[Annotation]) -> Iterator[Leftover]:
        for annotation in annotations:
            if not annotation.is_visible:
                continue
            filled = read_field(annotation.entries, annotation.page, annotation.box)
            self._add_field(filled)
            text = None if filled else annotation.read_text(self._document.rsrcmgr)
            if text is not None:
                yield text


# pdfminer.six reads as much of a broken file as it can and says nothing about the rest. A schema could then account
# for every character that is left, so the two ways of losing text are errors here: data that does not decompress, and
# an object that is not there. pdfminer.six is not strict all the time, because it would then refuse harmless flaws
# that many producers leave.


def _refuse_corrupt_data(data: bytes) -> bytes:
    # Some producers mark an empty stream as compressed.
    if not data:
        return data
    message = f"{len(data)} bytes do not decompress"
    raise PDFException(message)


class _StrictLzwDecoder(lzw.LZWDecoder):
    """Refuses corrupt data, where the original decoder ends without a word."""

    def feed(self, code: int) -> bytes:
        """Decodes one code."""
        try:
            return super().feed(code)
        except lzw.CorruptDataError as error:
            message = f"LZW code {code} is not in the table"
            raise PDFException(message) from error


def _decode_lzw(data: bytes) -> bytes:
    return b"".join(_StrictLzwDecoder(BytesIO(data)).run())


# They are used for everything that pdfminer.six decompresses, also for forms, fonts and the objects themselves.
pdf_objects.decompress_corrupted = _refuse_corrupt_data
pdf_objects.lzwdecode = _decode_lzw  # type: ignore[attr-defined]  # pdftypes calls it by this name


@contextmanager
def _strict() -> Iterator[None]:
    """Makes pdfminer.six raise an error for an object that is not there."""
    settings.STRICT = True
    try:
        yield
    finally:
        settings.STRICT = False


def _check_pages(pages: list[pdfplumber.page.Page]) -> None:
    checked: set[int | None] = set()
    for page in pages:
        for stream in page.page_obj.contents:
            pdf_objects.stream_value(stream)
        _check_resources(page.page_obj.resources, checked)


def _check_resources(resources: object, checked: set[int | None]) -> None:
    """Looks for every font and form, also in the forms themselves, which may refer to each other in a circle."""
    kinds = pdf_objects.dict_value(resources)
    for font in pdf_objects.dict_value(kinds.get("Font", {})).values():
        pdf_objects.dict_value(font)
    for reference in pdf_objects.dict_value(kinds.get("XObject", {})).values():
        _check_drawing(pdf_objects.stream_value(reference), checked)


def _check_drawing(drawing: pdf_objects.PDFStream, checked: set[int | None]) -> None:
    kind = pdf_objects.resolve1(drawing.get("Subtype"))
    # pdfminer.six does not follow a reference here and would leave out the drawing.
    drawing.attrs["Subtype"] = kind
    is_form = literal_name(kind) == "Form"
    if is_form and drawing.objid not in checked:
        checked.add(drawing.objid)
        # pdfminer.six leaves out a form without this entry.
        pdf_objects.list_value(drawing.get("BBox"))
        _check_resources(drawing.get("Resources", {}), checked)
