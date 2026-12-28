"""Knows the forms of numbers, codes and names, so that a second text beside one is not read as a part of it."""

import re

# Such as "Fax: 23". A colon behind a digit or in "c/o:" is no sign of a label, nor is one without a space behind it.
WORDS_AND_COLON = re.compile(r"(?<![0-9])(?<![cC]/[oO]):(?=\s|$)")


def read_number(text: str) -> str | None:
    """Accepts a number such as `BW1N41QZ-0417`. It has a digit, and a gap only where it goes on in the next line."""
    return read_code(text) if re.search("[0-9]", text) else None


def read_code(text: str) -> str | None:
    """Accepts a code, which may have only letters. It has a gap only where it goes on in the next line."""
    words = [line.split() for line in text.split("\n")]
    has_gap = any(len(parts) != 1 for parts in words)
    return None if has_gap else text


def read_name(text: str) -> str | None:
    """Accepts a name, unless something like `Fax: 23` stands in it."""
    return None if WORDS_AND_COLON.search(text) else text
