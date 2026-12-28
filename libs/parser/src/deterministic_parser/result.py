"""The answer of the parser: one envelope for every status."""

from decimal import Decimal
from enum import StrEnum
from types import MappingProxyType
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, SerializationInfo, WithJsonSchema, computed_field

if TYPE_CHECKING:
    from collections.abc import Mapping


class UnreadableReason(StrEnum):
    """Why a file cannot be read at all."""

    EMPTY = "empty"
    NOT_A_PDF = "not_a_pdf"
    ENCRYPTED = "encrypted"
    DAMAGED = "damaged"
    TOO_LARGE = "too_large"
    TOO_MANY_PAGES = "too_many_pages"
    TIMEOUT = "timeout"
    TOO_MUCH_MEMORY = "too_much_memory"
    CRASHED = "crashed"


REASON_MESSAGES: Mapping[UnreadableReason, str] = MappingProxyType(
    {
        UnreadableReason.EMPTY: "The file is empty.",
        UnreadableReason.NOT_A_PDF: "The file is not a PDF.",
        UnreadableReason.ENCRYPTED: "The PDF is encrypted and does not open without a password.",
        UnreadableReason.DAMAGED: "The PDF is damaged.",
        UnreadableReason.TOO_LARGE: "The file is larger than the limit.",
        UnreadableReason.TOO_MANY_PAGES: "The PDF has more pages than the limit.",
        UnreadableReason.TIMEOUT: "Reading the PDF took longer than the limit.",
        UnreadableReason.TOO_MUCH_MEMORY: "Reading the PDF took more memory than the limit.",
        UnreadableReason.CRASHED: "Reading the PDF crashed the parser.",
    },
)


# The model belongs to the schema, so the description of the format cannot know its fields.
AnyData = WithJsonSchema({"type": "object", "additionalProperties": True})


def _write_data(data: object, context: SerializationInfo) -> object:
    """Writes decimals in JSON with the digits that are printed. Pydantic would write "1E-12" for "0.000000000001"."""
    if isinstance(data, BaseModel):
        data = data.model_dump()
    if isinstance(data, dict):
        return {name: _write_data(part, context) for name, part in data.items()}
    if isinstance(data, list | tuple):
        return [_write_data(part, context) for part in data]
    if isinstance(data, Decimal) and context.mode_is_json():
        return f"{data:f}"
    return data


WrittenData = PlainSerializer(_write_data)
OutputData = Annotated[BaseModel, WrittenData, AnyData]
PartialData = Annotated[dict[str, object], WrittenData, AnyData]


class ResultModel(BaseModel):
    """Base of every part of a result."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        # The JSON always has every field, so its description must not call any of them optional.
        json_schema_serialization_defaults_required=True,
    )


class SchemaVersion(ResultModel):
    """Names one version of a schema, such as invoice, Wise Web, 0001."""

    document_type: str
    name: str
    version: str


class Box(ResultModel):
    """A rectangle on a page, in points from the top left corner."""

    left: float
    top: float
    right: float
    bottom: float


class ParseWarning(ResultModel):
    """Something the user should check; it does not prevent a success."""

    code: str = Field(description="Stable name of the kind of warning, for programs")
    message: str = Field(description="For reading; the wording may change")
    page: int | None = Field(default=None, description="Counted from 1")
    character_count: int | None = Field(default=None, description="How many characters it is about")
    label: str | None = Field(default=None, description="What the label stands for, if it is about one")
    text: str | None = Field(default=None, description="The printed text that it is about")
    box: Box | None = Field(default=None, description="Where the text is")


class Image(ResultModel):
    """An image in the document."""

    page: int = Field(description="Counted from 1")
    box: Box


class Link(ResultModel):
    """A link in the document."""

    page: int = Field(description="Counted from 1")
    box: Box
    url: str | None = Field(description="Empty for a link inside the document")


class Leftover(ResultModel):
    """Visible text that the schema could not account for."""

    text: str
    page: int = Field(description="Counted from 1")
    box: Box


class FormField(ResultModel):
    """A filled form field that the schema did not handle."""

    name: str
    text: str
    page: int | None = Field(description="Counted from 1; empty for a field that is on no page")
    box: Box | None


class VariableText(ResultModel):
    """Text that is no data but may differ between documents of the layout, such as a legal notice."""

    name: str
    text: str


class SchemaMatch(ResultModel):
    """What one of several schemas read completely."""

    schema_version: SchemaVersion
    data: OutputData
    variable_texts: tuple[VariableText, ...] = ()
    warnings: tuple[ParseWarning, ...] = ()


class Envelope(ResultModel):
    """What every result has; a part that does not apply is empty."""

    status: str
    schema_version: SchemaVersion | None = None
    data: OutputData | PartialData | None = None
    variable_texts: tuple[VariableText, ...] = ()
    warnings: tuple[ParseWarning, ...] = ()
    images: tuple[Image, ...] = ()
    links: tuple[Link, ...] = ()


class Complete(Envelope):
    """Exactly one schema accounted for every visible character."""

    status: Literal["complete"] = "complete"
    schema_version: SchemaVersion
    data: OutputData


class Incomplete(Envelope):
    """No schema read the file completely; this is the best match."""

    status: Literal["incomplete"] = "incomplete"
    schema_version: SchemaVersion
    data: PartialData = Field(description="What was read; it need not satisfy the output model")
    is_partial: Literal[True] = Field(default=True, description="Says that the data is not complete")
    leftovers: tuple[Leftover, ...] = ()
    form_fields: tuple[FormField, ...] = Field(default=(), description="Filled fields that the schema did not handle")
    failure: str | None = Field(default=None, description="The error that stopped the schema, if there was one")


class Ambiguous(Envelope):
    """Several schemas read the file completely, so none of them is chosen."""

    status: Literal["ambiguous"] = "ambiguous"
    schema_version: None = None
    data: None = None
    matches: tuple[SchemaMatch, ...] = Field(min_length=2)


class UnknownLayout(Envelope):
    """No schema recognised the file."""

    status: Literal["unknown_layout"] = "unknown_layout"
    schema_version: None = None
    data: None = None


class NoReadableText(Envelope):
    """The file has no text, so OCR may help."""

    status: Literal["no_readable_text"] = "no_readable_text"
    schema_version: None = None
    data: None = None


class UnreadableFile(Envelope):
    """The file cannot be read at all."""

    status: Literal["unreadable_file"] = "unreadable_file"
    schema_version: None = None
    data: None = None
    reason: UnreadableReason

    @computed_field(description="For reading; the wording may change")  # type: ignore[prop-decorator]
    @property
    def message(self) -> str:
        """Says the reason in a sentence."""
        return REASON_MESSAGES[self.reason]


ParseResult = Annotated[
    Complete | Incomplete | Ambiguous | UnknownLayout | NoReadableText | UnreadableFile,
    Field(discriminator="status"),
]


def serialize_result(answer: ParseResult) -> str:
    """Writes a result as the JSON that every adapter returns: decimals are strings of plain digits and dates are ISO."""
    return answer.model_dump_json(indent=2)
