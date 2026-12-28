"""Invoices of the tests."""

from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from deterministic_parser.schema import DocumentType
from pydantic import BaseModel

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


class Invoice(BaseModel):
    """What every invoice may have."""

    invoice_number: str | None = None
    total: Decimal | None = None


def check(first_page: Text) -> bool:
    """Looks for the word."""
    return first_page.search("(?i)invoice") is not None


DOCUMENT_TYPE = DocumentType(model=Invoice, check=check)
