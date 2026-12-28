"""Invoices, whatever their layout."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from decimal import Decimal  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from pydantic import BaseModel

from deterministic_parser.schema import DocumentType

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


class Invoice(BaseModel):
    """What every invoice may have. A field moves here only when several schemas prove that it means the same."""

    invoice_number: str | None = None
    issue_date: date | None = None
    due_date: date | None = None
    # An ISO 4217 code.
    currency: str | None = None
    total: Decimal | None = None


def check(first_page: Text) -> bool:
    """Accepts any text: an invoice can be in any language, so no wording can rule one out."""
    return bool(first_page)


DOCUMENT_TYPE = DocumentType(model=Invoice, check=check)
