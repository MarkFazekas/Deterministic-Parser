"""Terms and conditions of the tests."""

from typing import TYPE_CHECKING

from deterministic_parser.schema import DocumentType
from pydantic import BaseModel

if TYPE_CHECKING:
    from deterministic_parser.schema import Text


class Terms(BaseModel):
    """What all terms have."""

    title: str


def check(first_page: Text) -> bool:
    """Looks for the usual title."""
    return first_page.find_words("Terms and Conditions") is not None


DOCUMENT_TYPE = DocumentType(model=Terms, check=check)
