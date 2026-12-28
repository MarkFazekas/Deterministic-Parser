"""Reads the names that fonts give to their letters, as far as the names are standard ones."""

import re
from typing import TYPE_CHECKING
from unicodedata import category

from pdfminer.encodingdb import EncodingDB
from pdfminer.glyphlist import glyphname2unicode
from pdfminer.pdftypes import dict_value, int_value, list_value, resolve1
from pdfminer.psparser import literal_name

from deterministic_parser.extraction.outlines import unify
from deterministic_parser.extraction.validity import is_valid

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

# What the standard allows for letters that are not in Adobe's list: one or more codes of four digits, or a longer one.
SHORT_CODES = re.compile("uni((?:[0-9A-F]{4})+)")
LONG_CODE = re.compile("u([0-9A-F]{4,6})")
HEXADECIMAL = 16
LAST_CODE = 0x10FFFF
# The end of a name says which form of the letter it is. Only these forms differ in nothing but their height or width.
# Others may change the meaning, such as a raised digit, which is an exponent.
PLAIN_FORMS = frozenset(("", "case", "lf", "lnum", "pnum", "tf", "tnum"))
PRIVATE_USE = "Co"
# A font with it has signs of its own instead of the usual letters.
SYMBOLIC_FLAG = 4


def read_name(name: str) -> str | None:
    """Returns the letter or the letters that a standard name stands for, or nothing if it is not certain."""
    base, _, form = name.partition(".")
    if form not in PLAIN_FORMS:
        return None
    parts = base.split("_")
    return _join(map(_read_part, parts))


def find_stated_letter(entries: Mapping[str, object], code: int) -> str | None:
    """Returns the letter that the encoding of a font names for a code, or nothing if it names none."""
    descriptor = dict_value(entries.get("FontDescriptor", {}))
    is_symbolic = int_value(descriptor.get("Flags", 0)) & SYMBOLIC_FLAG
    if is_symbolic and literal_name(entries.get("Subtype")) == "TrueType":
        # Viewers do not use the encoding of such a font.
        return None
    encoding = resolve1(entries.get("Encoding"))
    if not isinstance(encoding, dict):
        return _find_common_letter(encoding, code)
    changes = _read_changes(list_value(encoding.get("Differences", [])))
    name = changes.get(code)
    if name is None:
        return _find_common_letter(resolve1(encoding.get("BaseEncoding")), code)
    return read_name(name)


def _read_changes(changes: Iterable[object]) -> dict[int, str]:
    """Reads the names that an encoding states; each number is the code of the name after it."""
    names = {}
    code = 0
    for change in changes:
        if isinstance(change, int):
            code = change
        else:
            names[code] = literal_name(change)
            code += 1
    return names


def _find_common_letter(encoding: object, code: int) -> str | None:
    """Looks into an encoding that the PDF only names, because every program knows it."""
    letters = EncodingDB.encodings.get(literal_name(encoding), {})
    return _join([letters.get(code, "")])


def _read_part(part: str) -> str:
    """Returns an empty text for an unknown name."""
    known = glyphname2unicode.get(part)
    if known is not None:
        return known
    short = SHORT_CODES.fullmatch(part)
    if short:
        codes = bytes.fromhex(short[1])
        return codes.decode("utf-16-be", "replace")
    long = LONG_CODE.fullmatch(part)
    number = int(long[1], HEXADECIMAL) if long else LAST_CODE + 1
    return "" if number > LAST_CODE else chr(number)


def _join(letters: Iterable[str]) -> str | None:
    """Returns nothing if a letter is missing, or if one of them is a gap or has no meaning."""
    parts = list(letters)
    text = unify("".join(parts))
    has_gap = "" in parts or any(map(str.isspace, text))
    if has_gap or PRIVATE_USE in map(category, text):
        return None
    return text if is_valid(text) else None
