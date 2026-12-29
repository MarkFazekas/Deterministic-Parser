"""Tells what a seller prints below its name: a web address, an email address or a telephone number.

Each line has one of these forms. So it is not read as free text, in which a stray word would be accepted.
"""

import re

ADDRESS = re.compile(r"(?=.*[^\W\d_])\S+[.@/]\S+")
# Only a telephone number can have a space.
NUMBER = re.compile(r"[+]?(?=(?:\D*[0-9]){7})[0-9 ()./-]+")
DAY = "[0-3]?[0-9]"
YEAR = "[0-9]{2}(?:[0-9]{2})?"
SEPARATOR = " ?([./-]) ?"
YEAR_LAST = rf"{DAY}{SEPARATOR}{DAY} ?\1 ?{YEAR}"
YEAR_FIRST = rf"[0-9]{{4}}{SEPARATOR}{DAY} ?\1 ?{DAY}"
# An amount or a date has the characters of a number. A few telephone numbers look like one too, and stay leftovers.
OTHER_NUMBERS = (
    re.compile("(?<![0-9.])[0-9]+[.][0-9]{1,3}(?![0-9.])"),
    re.compile(f"(?<![0-9./-]){YEAR_LAST}(?![0-9./-])"),
    re.compile(f"(?<![0-9./-]){YEAR_FIRST}(?![0-9./-])"),
)
# The same with a currency or the name of a month, which has letters like an address.
OTHER_ADDRESS = re.compile(r"[^\W\d_]{0,3}\W?[0-9][0-9.,]*\W?[^\W\d_]{0,3}|[0-9]+[./-]\w+[./-][0-9]+")


def is_contact(text: str) -> bool:
    """Tells whether a line is a whole address or number, and neither a date nor an amount."""
    if ADDRESS.fullmatch(text):
        return OTHER_ADDRESS.fullmatch(text) is None
    if NUMBER.fullmatch(text) is None:
        return False
    return not any(other.search(text) for other in OTHER_NUMBERS)
