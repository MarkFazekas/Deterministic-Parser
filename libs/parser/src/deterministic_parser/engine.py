"""Reads one PDF with a library, without any protection against a file that hangs or crashes."""

from array import array
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import BaseModel, ValidationError

from deterministic_parser.claims import LaidOutDocument, Progress
from deterministic_parser.document import Document
from deterministic_parser.extraction import ExtractedDocument, ExtractionError, extract
from deterministic_parser.header import count_ignored, cut_before_header
from deterministic_parser.result import (
    Ambiguous,
    Complete,
    Incomplete,
    NoReadableText,
    ParseResult,
    ParseWarning,
    SchemaMatch,
    SchemaVersion,
    UnknownLayout,
    UnreadableFile,
)
from deterministic_parser.text import SchemaError

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from deterministic_parser.extraction import CharacterTable
    from deterministic_parser.library import SchemaEntry, SchemaLibrary
    from deterministic_parser.limits import Limits
    from deterministic_parser.text import Text


INVISIBLE_TEXT = "invisible_text"


@dataclass(frozen=True, slots=True)
class Attempt:
    """What one candidate made of the document."""

    version: SchemaVersion
    progress: Progress
    data: BaseModel | None = None
    failure: str | None = None

    @property
    def match(self) -> SchemaMatch | None:
        """The complete result, if everything is accounted for."""
        progress = self.progress
        if self.data is None or progress.count_leftovers() or progress.list_form_fields():
            return None
        return SchemaMatch(
            schema_version=self.version,
            data=self.data,
            variable_texts=tuple(progress.variable_texts),
            warnings=tuple(progress.warnings),
        )

    def list_warnings(self, general: Sequence[ParseWarning]) -> tuple[ParseWarning, ...]:
        """Lists the warnings about the file and those of the schema, without invisible text that the schema knows."""
        kept = list(general)
        for warning in general:
            if warning.code == INVISIBLE_TEXT and warning.page in self.progress.known_invisible:
                kept.remove(warning)
        return (*kept, *self.progress.warnings)

    @property
    def rank(self) -> tuple[int, str, str, str]:
        """Puts the best match first."""
        version = self.version
        return self.progress.count_leftovers(), version.name, version.document_type, version.version


def read_pdf(pdf: bytes, library: SchemaLibrary, limits: Limits) -> ParseResult:
    """Extracts the document and asks the schemas of the library."""
    try:
        extracted = extract(cut_before_header(pdf), limits.max_pages)
    except ExtractionError as error:
        return UnreadableFile(reason=error.reason)
    warnings = (
        *_warn_about_ignored(pdf),
        *_warn_about_invisible(extracted),
        *_warn_about_repeated(extracted),
        *_warn_about_identified(extracted),
        *_warn_about_same_pages(extracted),
    )
    if not extracted.has_readable_text:
        return NoReadableText(warnings=warnings)
    attempts = list(_try_candidates(LaidOutDocument(extracted), library))
    return _choose(attempts, extracted, warnings) if attempts else UnknownLayout(warnings=warnings)


def _warn_about_ignored(pdf: bytes) -> Iterator[ParseWarning]:
    count = count_ignored(pdf)
    if count:
        yield ParseWarning(
            code="bytes_before_header",
            message=f"The file has {count} bytes before the start of the PDF; they are not part of the data.",
        )


def _warn_about_invisible(extracted: ExtractedDocument) -> Iterator[ParseWarning]:
    for page in extracted.pages:
        if page.invisible_count:
            yield ParseWarning(
                code=INVISIBLE_TEXT,
                message=f"Page {page.number} has text that cannot be seen; it is not part of the data.",
                page=page.number,
                character_count=page.invisible_count,
            )


def _warn_about_repeated(extracted: ExtractedDocument) -> Iterator[ParseWarning]:
    for page in extracted.pages:
        if page.repeated_count:
            yield ParseWarning(
                code="repeated_text",
                message=f"Page {page.number} has letters that are printed twice at the same place; each counts once.",
                page=page.number,
                character_count=page.repeated_count,
            )


def _warn_about_identified(extracted: ExtractedDocument) -> Iterator[ParseWarning]:
    counts = {page.number: page.identified_count for page in extracted.pages if page.identified_count}
    if counts:
        numbers = ", ".join(map(str, counts))
        yield ParseWarning(
            code="identified_letters",
            message=f"The PDF does not say which letters some of its characters are; the font does. Pages: {numbers}.",
            page=next(iter(counts)) if len(counts) == 1 else None,
            character_count=sum(counts.values()),
        )


def _warn_about_same_pages(extracted: ExtractedDocument) -> Iterator[ParseWarning]:
    """Finds pages that are there twice, for example because somebody has put the file together wrongly."""
    # A look-up and no comparison of all pages with each other, because a file can have many similar ones.
    known: dict[tuple[str, bytes], int] = {}
    for page in extracted.pages:
        first = known.setdefault(_describe_text(page.characters), page.number)
        if page.characters.texts and first != page.number:
            yield ParseWarning(
                code="repeated_page",
                message=f"Page {page.number} has the same text at the same places as page {first}.",
                page=page.number,
            )


def _describe_text(characters: CharacterTable) -> tuple[str, bytes]:
    """Returns the text, and where each of its letters is."""
    places = array("d")
    for edges in (characters.left, characters.top, characters.right, characters.bottom):
        places.extend(edges)
    return "".join(characters.texts), places.tobytes()


def _try_candidates(laid_out: LaidOutDocument, library: SchemaLibrary) -> Iterator[Attempt]:
    first_page = _find_first_page(laid_out)
    for type_entry in library.find_types():
        # A check that raises an error cannot rule the file out, and the error must not stay unnoticed.
        try:
            is_match = type_entry.might_match(first_page)
        except (Exception, SystemExit) as error:  # noqa: BLE001 -- the code of a document type may raise anything
            yield from (_give_up(entry, Progress(laid_out), error) for entry in type_entry.schemas)
        else:
            attempts = (_try_schema(entry, laid_out, first_page) for entry in type_entry.schemas if is_match)
            yield from (attempt for attempt in attempts if attempt is not None)


def _find_first_page(laid_out: LaidOutDocument) -> Text:
    """Returns the first page with text, or an empty one."""
    for index, page in enumerate(laid_out.extracted.pages):
        if page.characters.texts:
            return laid_out.select_page(index)
    return laid_out.select_page(0)


def _try_schema(entry: SchemaEntry, laid_out: LaidOutDocument, first_page: Text) -> Attempt | None:
    progress = Progress(laid_out)
    try:
        return _read(entry, laid_out, progress) if entry.might_match(first_page) else None
    except (Exception, SystemExit) as error:  # noqa: BLE001 -- the code of a schema may raise anything
        return _give_up(entry, progress, error)


def _read(entry: SchemaEntry, laid_out: LaidOutDocument, progress: Progress) -> Attempt:
    schema = entry.load()
    schema.read(Document(laid_out, progress, schema.labels))
    if progress.double_claim is not None:
        raise SchemaError(progress.double_claim)
    # A field that the model does not have would otherwise be dropped without a word.
    data = schema.model.model_validate(progress.fields, extra="forbid")
    return Attempt(entry.version, progress, data)


def _give_up(entry: SchemaEntry, progress: Progress, error: Exception | SystemExit) -> Attempt:
    if isinstance(error, MemoryError):
        # It is a limit of the file and not a fault of the schema.
        raise error
    failure = f"{type(error).__name__}: {error}"
    if isinstance(error, ValidationError):
        failure = f"The data does not fit the output model: {_describe(error)}"
    return Attempt(entry.version, progress, failure=failure)


def _describe(error: ValidationError) -> str:
    descriptions = []
    for problem in error.errors():
        place = ".".join(map(str, problem["loc"]))
        descriptions.append(f"{place}: {problem['msg']}")
    return "; ".join(descriptions)


def _choose(attempts: list[Attempt], extracted: ExtractedDocument, warnings: tuple[ParseWarning, ...]) -> ParseResult:
    images = tuple(image for page in extracted.pages for image in page.images)
    links = tuple(link for page in extracted.pages for link in page.links)
    ranked = sorted(attempts, key=lambda attempt: attempt.rank)
    matches = [match for attempt in ranked if (match := attempt.match) is not None]
    if len(matches) > 1:
        return Ambiguous(matches=tuple(matches), warnings=warnings, images=images, links=links)
    # One without leftovers can still have failed, so the complete one need not be the first.
    complete = (attempt for attempt in ranked if attempt.match)
    best = next(complete, ranked[0])
    if not matches:
        return Incomplete(
            schema_version=best.version,
            data=best.progress.fields,
            variable_texts=tuple(best.progress.variable_texts),
            warnings=best.list_warnings(warnings),
            images=images,
            links=links,
            leftovers=best.progress.list_leftovers(),
            form_fields=best.progress.list_form_fields(),
            failure=best.failure,
        )
    match = matches[0]
    return Complete(
        schema_version=match.schema_version,
        data=match.data,
        variable_texts=match.variable_texts,
        warnings=best.list_warnings(warnings),
        images=images,
        links=links,
    )
