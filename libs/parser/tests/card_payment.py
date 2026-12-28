"""Reads made-up statements for the tests of Transaction statement / Card Payment."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete
from made_statements import MadeStatement, make_statement

if TYPE_CHECKING:
    from collections.abc import Collection, Mapping

Texts = dict[str, str]

PLAIN = MadeStatement()


def vary(**changes: Any) -> MadeStatement:  # noqa: ANN401 -- the fields have different types
    """Changes some fields of the plain statement."""
    return replace(PLAIN, **changes)


def leave_out(texts: Mapping[str, str], names: Collection[str]) -> Texts:
    kept = dict(texts)
    for name in names:
        kept.pop(name)
    return kept


def read_complete(statement: MadeStatement) -> Complete:
    return parse_as(Complete, make_statement(statement), SHIPPED_LIBRARY)


def read_fields(statement: MadeStatement) -> dict[str, object]:
    """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
    return read_complete(statement).data.model_dump(mode="json", exclude_none=True)


def read_texts(statement: MadeStatement) -> Texts:
    """Returns the variable texts of a complete parse."""
    texts = read_complete(statement).variable_texts
    return {text.name: text.text for text in texts}


def list_warnings(statement: MadeStatement) -> list[str]:
    return [warning.code for warning in read_complete(statement).warnings]


def read_incomplete(statement: MadeStatement) -> Incomplete:
    return parse_as(Incomplete, make_statement(statement), SHIPPED_LIBRARY)


def list_leftovers(statement: MadeStatement) -> list[str]:
    return [leftover.text for leftover in read_incomplete(statement).leftovers]
