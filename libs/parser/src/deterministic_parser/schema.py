"""Everything that the author of a schema needs; the guide is in `schemas/README.md`."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from deterministic_parser.columns import Columns
from deterministic_parser.document import Document, Fields
from deterministic_parser.label import Label
from deterministic_parser.labelled import Labelled
from deterministic_parser.layout import CELL_GAP
from deterministic_parser.text import SchemaError, Text

if TYPE_CHECKING:
    from collections.abc import Callable

    from pydantic import BaseModel

__all__ = (  # noqa: WPS410 -- it is the only way to export that ruff, flake8 and mypy all accept
    "CELL_GAP",
    "Columns",
    "Document",
    "DocumentType",
    "Fields",
    "Label",
    "Labelled",
    "Schema",
    "SchemaError",
    "Text",
)


@dataclass(frozen=True, slots=True)
class DocumentType:
    """A document type: the output model that all its schemas inherit from, and a cheap check of the first page."""

    model: type[BaseModel]
    check: Callable[[Text], bool]


@dataclass(frozen=True, slots=True)
class Schema:
    """A schema version: its output model, the function that reads a document, and all labels that it uses.

    The labels are declared together, so that a label at the place of another one is noticed.
    """

    model: type[BaseModel]
    read: Callable[[Document], None]
    labels: tuple[Label, ...] = ()
