"""Everything that the author of a schema needs; the guide is in `schemas/README.md`."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from deterministic_parser.document import Document, Fields
from deterministic_parser.label import Label
from deterministic_parser.text import SchemaError, Text

if TYPE_CHECKING:
    from collections.abc import Callable

    from pydantic import BaseModel

__all__ = ["Document", "DocumentType", "Fields", "Label", "Schema", "SchemaError", "Text"]


@dataclass(frozen=True, slots=True)
class DocumentType:
    """A document type: the output model that all its schemas inherit from, and a cheap check of the first page."""

    model: type[BaseModel]
    check: Callable[[Text], bool]


@dataclass(frozen=True, slots=True)
class Schema:
    """A schema version: its output model and the function that reads a document."""

    model: type[BaseModel]
    read: Callable[[Document], None]
