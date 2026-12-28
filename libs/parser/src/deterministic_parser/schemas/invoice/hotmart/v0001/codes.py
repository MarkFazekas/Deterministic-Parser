"""Knows the forms of the numbers and codes, so that nothing else is taken for a part of one."""

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from deterministic_parser.schema import Text

# Letters and digits without a space, such as "TX-880417", with at least one digit.
CODE = re.compile("(?=[^0-9]*[0-9])[A-Za-z0-9]+(?:[-/._][A-Za-z0-9]+)*")
DATE = re.compile(r"[0-9]{4}([-/.])[0-9]{1,2}\1[0-9]{1,2}|[0-9]{1,2}([-/.])[0-9]{1,2}\2(?:[0-9]{2}){1,2}")
# A country, and a number that is long enough to be no part of an address.
COUNTRY_AND_NUMBER = re.compile("[A-Z]{2} ?(?=[A-Z]*[0-9])[0-9A-Z]{6,}")
EMAIL_ADDRESS = re.compile(r"[^\s@:]+@[^\s@:]+[.][^\s@:]+")


def is_code(lines: Sequence[Text]) -> bool:
    """Tells whether the lines are a code, which can be broken anywhere."""
    text = join(lines)
    return CODE.fullmatch(text) is not None and not DATE.fullmatch(text)


def is_country_and_number(lines: Sequence[Text]) -> bool:
    """Tells whether the lines are a VAT number that starts with its country, such as "EX 00000000"."""
    return COUNTRY_AND_NUMBER.fullmatch(join(lines)) is not None


def is_email(lines: Sequence[Text]) -> bool:
    """Tells whether the lines are one e-mail address."""
    return EMAIL_ADDRESS.fullmatch(join(lines)) is not None


def join(lines: Sequence[Text]) -> str:
    """Joins the lines of a long word."""
    return "".join(line.text for line in lines)
