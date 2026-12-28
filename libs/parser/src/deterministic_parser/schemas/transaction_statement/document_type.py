"""Transaction statements: documents of a bank about one or more transactions of an account."""

from datetime import date  # noqa: TC003 -- Pydantic needs it at run time
from typing import TYPE_CHECKING

from pydantic import BaseModel

from deterministic_parser.schema import DocumentType

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


class TransactionStatement(BaseModel):
    """What every statement may have. A field moves here only when several schemas prove that it means the same."""

    # When the bank made the document. It is not the date of a transaction.
    issue_date: date | None = None
    # The two ways to say which account it is about; some countries have only the second one.
    iban: str | None = None
    account_number: str | None = None
    # The ISO 4217 code of the account. A transaction may have another one.
    currency: str | None = None


def check(first_page: Text) -> bool:
    """Accepts any text: a statement can be in any language, so no wording can rule one out."""
    return bool(first_page)


DOCUMENT_TYPE = DocumentType(model=TransactionStatement, check=check)
