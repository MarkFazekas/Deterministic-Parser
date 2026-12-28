"""Tests of the parts of the result format that the empty library cannot show yet."""

import json
from datetime import date
from decimal import Decimal
from types import MappingProxyType

from deterministic_parser import Ambiguous, Complete, Incomplete, ParseResult, serialize_result
from deterministic_parser.result import SchemaMatch, SchemaVersion, VariableText
from pydantic import BaseModel, TypeAdapter


class Bill(BaseModel):
    """An output model."""

    total: Decimal
    due: date


VERSION = SchemaVersion(document_type="invoice", name="example", version="0001")
DUE = date(2026, 1, 2)
BILL = Bill(total=Decimal("1.10"), due=DUE)
BILL_JSON = MappingProxyType({"total": "1.10", "due": "2026-01-02"})
NOTICE = VariableText(name="notice", text="Pay in time.")
NOTICE_JSON = MappingProxyType({"name": "notice", "text": "Pay in time."})


def test_complete_result() -> None:
    complete = Complete(schema_version=VERSION, data=BILL, variable_texts=(NOTICE,))
    answer = json.loads(serialize_result(complete))

    assert answer["data"] == BILL_JSON
    assert answer["variable_texts"] == [NOTICE_JSON]


def test_partial_data() -> None:
    incomplete = Incomplete(schema_version=VERSION, data={"total": BILL.total, "bill": BILL})
    answer = json.loads(serialize_result(incomplete))

    assert answer["data"] == {"total": "1.10", "bill": BILL_JSON}
    assert answer["variable_texts"] == []


def test_ambiguous_result() -> None:
    match = SchemaMatch(schema_version=VERSION, data=BILL, variable_texts=(NOTICE,))
    answer = json.loads(serialize_result(Ambiguous(matches=(match, match))))

    assert answer["matches"][1]["data"] == BILL_JSON
    assert answer["matches"][1]["variable_texts"] == [NOTICE_JSON]
    assert answer["variable_texts"] == []


def test_json_schema_allows_any_data() -> None:
    parts = TypeAdapter[ParseResult](ParseResult).json_schema(mode="serialization")["$defs"]

    for name in ("Complete", "Incomplete", "SchemaMatch"):
        described = parts[name]["properties"]["data"]
        assert (described["type"], described["additionalProperties"]) == ("object", True)
