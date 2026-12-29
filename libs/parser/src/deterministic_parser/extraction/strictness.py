"""Makes pdfminer.six report what it would otherwise leave out or guess."""

from contextlib import contextmanager
from io import BytesIO
from typing import TYPE_CHECKING

from pdfminer import encodingdb, lzw, pdffont, settings
from pdfminer import pdftypes as pdf_objects
from pdfminer.pdfexceptions import PDFException
from pdfminer.psparser import PSLiteral, literal_name

from deterministic_parser.extraction.versions import is_last_version

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

    from pdfminer.pdfdocument import PDFDocument
    from pdfplumber.page import Page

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


class _KnownNames(encodingdb.EncodingDB):
    """Gives a character no value if the name of its glyph means nothing."""

    @classmethod
    def get_encoding(
        cls,
        name: str,
        diff: Iterable[object] | None = None,
    ) -> dict[int, str]:
        """Leaves out such characters, where pdfminer.six keeps the unrelated letter that the font has replaced."""
        changes = list(diff or ())
        encoding = dict(super().get_encoding(name, changes))
        code = 0
        for change in changes:
            if isinstance(change, int):
                code = change
            elif isinstance(change, PSLiteral):
                if not _is_known(change.name):
                    encoding.pop(code, None)
                code += 1
        return encoding


def _is_known(glyph_name: str | bytes) -> bool:
    try:
        encodingdb.name2unicode(str(glyph_name))
    except KeyError, ValueError:
        return False
    return True


pdffont.EncodingDB = _KnownNames  # type: ignore[attr-defined]  # pdffont imports it by this name


@contextmanager
def strict() -> Iterator[None]:
    """Makes pdfminer.six raise an error for an object that is not there."""
    settings.STRICT = True
    try:
        yield
    finally:
        settings.STRICT = False


def check_version(document: PDFDocument, pdf: bytes) -> None:
    """Raises an error if the file may have a later version than the one that pdfminer.six reads."""
    if not is_last_version(document, pdf):
        message = "the last version has no proper end"
        raise PDFException(message)


def check_pages(pages: list[Page]) -> None:
    """Raises an error if a part of the pages is missing or corrupt."""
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
