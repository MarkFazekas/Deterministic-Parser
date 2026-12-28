"""Bank statements of the tests."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import DocumentType
from pydantic import BaseModel

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


class BankStatement(BaseModel):
    """What every bank statement has."""

    account: str


def check(first_page: Text) -> bool:
    """Looks for the title."""
    return first_page.find_words("Account statement") is not None


DOCUMENT_TYPE = DocumentType(model=BankStatement, check=check)
