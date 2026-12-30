"""Opens a PDF and reads its pages."""

from io import BytesIO
from typing import TYPE_CHECKING

import pdfplumber
from pdfminer.pdfdocument import PDFEncryptionError
from pdfplumber.utils.exceptions import PdfminerException

from deterministic_parser.extraction.content import PageContent
from deterministic_parser.extraction.extras import read_annotations, read_field, walk_fields
from deterministic_parser.extraction.geometry import find_frame
from deterministic_parser.extraction.pdfium import SecondOpinion
from deterministic_parser.extraction.records import ExtractedDocument, ExtractedPage, FilledField
from deterministic_parser.extraction.strictness import check_pages, check_version, strict
from deterministic_parser.result import UnreadableReason

if TYPE_CHECKING:
    from collections.abc import Iterator

    from deterministic_parser.extraction.extras import Annotation
    from deterministic_parser.result import Leftover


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
        check_version(document.doc, pdf)
        with strict():
            pages = document.pages
        if not pages:
            raise ExtractionError(UnreadableReason.DAMAGED)
        if len(pages) > max_pages:
            raise ExtractionError(UnreadableReason.TOO_MANY_PAGES)
        opinion = SecondOpinion(pdf)
        # pdfminer.six leaves out a page that does not say that it is one.
        if len(pages) != opinion.page_count:
            raise ExtractionError(UnreadableReason.DAMAGED)
        with strict():
            check_pages(pages)
        return _DocumentReader(document, opinion).read()


class _DocumentReader:
    """Reads the pages one after another."""

    def __init__(self, document: pdfplumber.pdf.PDF, opinion: SecondOpinion) -> None:
        self._document = document
        self._opinion = opinion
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
        number = page.page_number
        frame = find_frame(page.page_obj)
        drawn = PageContent(page.layout, frame, self._opinion)
        # Its objects take far more memory than the characters.
        page.close()
        annotations = list(read_annotations(page.page_obj.annots, number, frame))
        links = [annotation.read_link() for annotation in annotations if annotation.kind == "Link"]
        return ExtractedPage(
            number=number,
            height=frame.area.height,
            characters=drawn.reading.table,
            undecodable=drawn.undecodable,
            outside_content=(*drawn.pattern_texts, *self._read_annotations(annotations)),
            doubtful=drawn.doubtful,
            invisible_count=drawn.invisible_count,
            invisible_text=drawn.invisible_text,
            repeated_count=drawn.repeated_count,
            identified_count=drawn.reading.identified_count,
            images=drawn.images,
            links=tuple(links),
        )

    def _read_annotations(self, annotations: list[Annotation]) -> Iterator[Leftover]:
        for annotation in annotations:
            if not annotation.is_visible:
                continue
            filled = read_field(annotation.entries, annotation.page, annotation.box)
            self._add_field(filled)
            text = annotation.read_text(self._document.rsrcmgr, filled)
            if text is not None:
                yield text
