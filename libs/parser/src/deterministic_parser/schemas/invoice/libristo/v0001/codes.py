"""Checks the codes of the items, most of which are the numbers of books."""

import re
from typing import TYPE_CHECKING

from deterministic_parser.schemas.unusual_numbers import warn_about_form

if TYPE_CHECKING:
    from deterministic_parser.schema import Document, Text
    from deterministic_parser.schemas.invoice.libristo.v0001.find_table import Row

# Ten digits or more look like a book number, whose last sign can be an X.
LONG_NUMBER = "(?<![0-9])[0-9]{9,}[0-9X](?![0-9])"
# The two forms of a book number (ISBN-10 and ISBN-13), whose last sign proves the others.
BOOK_NUMBER = "[0-9]{9}[0-9X]|[0-9]{13}"
OLD_LENGTH = 10
OLD_DIVISOR = 11
DIVISOR = 10


def warn_about_code(document: Document, row: Row) -> None:
    """Warns about a long number that is not the number of a book, and about one that is not printed as a code."""
    if row.code is None:
        number = row.names[-1].search(f"{LONG_NUMBER}$")
        if number:
            message = f'"{number.text}" may be the code of the item, but it is printed as a part of the name.'
            document.warn("unusual_number", message, number)
    elif row.code.search(LONG_NUMBER):
        _warn_about_book_number(document, row.code)


def _warn_about_book_number(document: Document, code: Text) -> None:
    warn_about_form(document, code, "the number of a book", BOOK_NUMBER)
    if re.fullmatch(BOOK_NUMBER, code.text) and not _has_right_check_digit(code.text):
        message = f'"{code.text}" is not the number of a book, because its check digit is wrong.'
        document.warn("unusual_number", message, code)


def _has_right_check_digit(code: str) -> bool:
    digits = [OLD_LENGTH if sign == "X" else int(sign) for sign in code]
    if len(code) == OLD_LENGTH:
        places = enumerate(reversed(digits), start=1)
        weighed = [place * digit for place, digit in places]
        return sum(weighed) % OLD_DIVISOR == 0
    others = 3 * sum(digits[1::2])
    return (sum(digits[::2]) + others) % DIVISOR == 0
