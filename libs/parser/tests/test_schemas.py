"""Tests of the parse operation: how tiny schemas of three document types read a document."""

import json

import pytest
from deterministic_parser import Complete, SchemaLibrary, parse_pdf, serialize_result
from tiny_documents import INVOICE_PDF, STATEMENT_PDF, TERMS_PDF

TINY_LIBRARY = SchemaLibrary("tiny_schemas")


@pytest.mark.parametrize(
    ("pdf", "schema_version", "data", "variable_texts"),
    [
        (
            INVOICE_PDF,
            {"document_type": "invoice", "name": "acme", "version": "0001"},
            {
                "invoice_number": "A-17",
                "total": "39.67",
                "buyer": "Example Buyer Inc.\n1 Sample Street",
                "items": [
                    {"description": "Paper, white", "amount": "31.665"},
                    {"description": "Ink", "amount": "8.00"},
                ],
                "subtotal": "39.67",
                "discount": None,
            },
            [{"name": "notice", "text": "Please pay within 15 days."}],
        ),
        (
            STATEMENT_PDF,
            {"document_type": "bank-statement", "name": "river-bank", "version": "0001"},
            {
                "account": "1234-5678",
                "bookings": [
                    {"day": "2026-01-02", "text": "Rent", "amount": "-900.00"},
                    {"day": "2026-01-05", "text": "Salary", "amount": "2500.00"},
                ],
            },
            [],
        ),
        (
            TERMS_PDF,
            {"document_type": "terms", "name": "plain", "version": "0001"},
            {
                "title": "Terms and Conditions",
                "markdown": (
                    "## 1. Delivery\nWe deliver on working days:\n- by post\n- by courier\n"
                    "## 2. Payment\nPayment is due at once."
                ),
            },
            [],
        ),
    ],
    ids=["invoice", "bank statement", "terms"],
)
def test_complete_parse(pdf: bytes, schema_version: object, data: object, variable_texts: object) -> None:
    answer = parse_pdf(pdf, TINY_LIBRARY)
    parts = json.loads(serialize_result(answer))

    assert isinstance(answer, Complete), serialize_result(answer)
    assert parts["schema_version"] == schema_version
    assert parts["data"] == data
    assert parts["variable_texts"] == variable_texts
    assert parts["warnings"] == []
