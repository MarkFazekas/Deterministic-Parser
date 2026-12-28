"""The library of schemas that the parser compares a PDF with."""

import re
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
from typing import TYPE_CHECKING, TypeAliasType, get_args

from pydantic import BaseModel

from deterministic_parser.result import SchemaVersion
from deterministic_parser.schema import DocumentType, Schema
from deterministic_parser.text import SchemaError

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from types import ModuleType

    from deterministic_parser.text import Text

VERSION_FOLDER = re.compile(r"v\d{4}")


@dataclass(frozen=True, slots=True)
class SchemaEntry:
    """A schema version in the library, whose code is loaded only when it is needed."""

    type_package: str
    name_folder: str
    version_folder: str

    @property
    def version(self) -> SchemaVersion:
        """Its identity, which comes from the folders and is therefore unique."""
        return SchemaVersion(
            document_type=_to_name(self.type_package.rpartition(".")[2]),
            name=_to_name(self.name_folder),
            version=self.version_folder.removeprefix("v"),
        )

    def might_match(self, first_page: Text) -> bool:
        """Asks the cheap check, which is a module of its own, because loading all output models takes too long."""
        if VERSION_FOLDER.fullmatch(self.version_folder) is None:
            message = f'The folder "{self.version_folder}" of a schema version must have a name such as v0001'
            raise SchemaError(message)
        check: Callable[[Text], bool] = self._load("check").check
        return check(first_page)

    def load(self) -> Schema:
        """Loads the schema itself."""
        schema = self._load("schema").SCHEMA
        parent = _load_type(self.type_package).model
        if not isinstance(schema, Schema) or not issubclass(schema.model, parent):
            message = f"SCHEMA must be a Schema whose model inherits from {parent.__name__}"
            raise SchemaError(message)
        _refuse_floats(schema.model)
        return schema

    def _load(self, module: str) -> ModuleType:
        folders = (self.type_package, self.name_folder, self.version_folder)
        return import_module(".".join((*folders, module)))


@dataclass(frozen=True, slots=True)
class TypeEntry:
    """A document type in the library, with its schemas."""

    package: str
    schemas: tuple[SchemaEntry, ...]

    def might_match(self, first_page: Text) -> bool:
        """Asks the cheap check of the document type."""
        return _load_type(self.package).check(first_page)


@dataclass(frozen=True)
class SchemaLibrary:
    """The schemas one parse may use: those in the folders of a package, or none.

    The parse runs in a process of its own, so the package must be importable there.
    """

    package: str | None = None

    def find_types(self) -> Iterator[TypeEntry]:
        """Lists the document types and their schemas, which are folders, so that a new schema changes no other file."""
        if self.package is None:
            return
        for root in import_module(self.package).__path__:
            for folder in _list_folders(Path(root)):
                package = f"{self.package}.{folder.name}"
                schemas = (
                    SchemaEntry(package, name.name, version.name)
                    for name in _list_folders(folder)
                    for version in _list_folders(name)
                )
                yield TypeEntry(package, tuple(schemas))


def _refuse_floats(model: type[BaseModel]) -> None:
    """Looks through a model and everything that its fields can hold."""
    waiting: list[object] = [model]
    seen: list[object] = []
    while waiting:
        kind = waiting.pop()
        if kind is float:
            message = f"{model.__name__} has a field of the type float; a float cannot hold most amounts exactly"
            raise SchemaError(message)
        if kind not in seen:
            seen.append(kind)
            waiting += _list_parts(kind)


def _list_parts(kind: object) -> list[object]:
    """Lists the types in a type, such as those of the fields of a model or of the rows in a list."""
    if isinstance(kind, type) and issubclass(kind, BaseModel):
        return [field.annotation for field in kind.model_fields.values()]
    if isinstance(kind, TypeAliasType):
        return [kind.__value__]
    return list(get_args(kind))


def _load_type(package: str) -> DocumentType:
    declared: DocumentType = import_module(f"{package}.document_type").DOCUMENT_TYPE
    return declared


def _list_folders(parent: Path) -> list[Path]:
    folders = [path for path in parent.iterdir() if path.is_dir()]
    return sorted(folder for folder in folders if folder.name != "__pycache__")


def _to_name(folder: str) -> str:
    return folder.replace("_", "-")


SHIPPED_LIBRARY = SchemaLibrary("deterministic_parser.schemas")
