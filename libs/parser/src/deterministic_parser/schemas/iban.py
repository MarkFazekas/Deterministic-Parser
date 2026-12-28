"""Verifies the check digits of an IBAN."""

import re

IBAN = re.compile("[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}")
COUNTRY_AND_CHECK = 4
MODULUS = 97
# In this base, the digits and the letters from A to Z stand for the numbers from 0 to 35.
LETTERS_BASE = 36


def is_valid_iban(printed: str) -> bool:
    """Tells whether a text, with or without gaps, has the form of an IBAN and the right check digits (ISO 13616)."""
    compact = "".join(printed.split())
    if IBAN.fullmatch(compact) is None:
        return False
    turned = compact[COUNTRY_AND_CHECK:] + compact[:COUNTRY_AND_CHECK]
    numbers = [int(character, LETTERS_BASE) for character in turned]
    digits = "".join(map(str, numbers))
    return int(digits) % MODULUS == 1
