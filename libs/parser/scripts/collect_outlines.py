"""Collects the outlines of free fonts, so that the parser recognises a letter that a PDF does not name.

    uv run python libs/parser/scripts/collect_outlines.py <folder>

The folder holds the archives of `SOURCES`, downloaded from their addresses. No font enters the repository, only short
values (digests) of outlines. The privacy check allows the data file by its SHA-256, so a changed one needs a new line in
`apps/dev-loop/allowed.txt`. To add a font, check that its licence allows this use, and add it to `SOURCES`.
"""

import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING
from unicodedata import category
from zipfile import ZipFile

from deterministic_parser.extraction.font_program import Font, TrueTypeProgram
from deterministic_parser.extraction.outlines import DATA_FILE, unify
from fontTools.varLib.instancer import instantiateVariableFont  # type: ignore[import-untyped]  # it has no type information

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

# The weights that documents use, upright and slanted.
WEIGHTS = (400, 500, 600, 700)
STYLES = ("Regular", "Medium", "SemiBold", "Bold", "Italic", "MediumItalic", "SemiBoldItalic", "BoldItalic")
# The smallest size of the letters, which is the one for text.
TEXT_SIZE = 14
# Letters of the languages with Latin script, punctuation, currencies, arrows and common signs. An outline that
# they share with another letter, such as a Cyrillic one, is listed with all of its letters.
WANTED = re.compile(
    "[!-~\u00a1-\u017f\u0218-\u021b\u2010-\u203a\u2044\u20a0-\u20bf\u2116\u2122\u2190-\u2199\u2200-\u22ff]"
)
PRIVATE_USE = "Co"
# The kinds of replacement in a font: one glyph by another, and one that only wraps another kind.
SINGLE = 1
WRAPPED = 7
# The value of each axis of a variable font.
type Place = dict[str, float]
# An outline and the letters that it may stand for.
type Known = tuple[str, set[str]]


@dataclass(frozen=True)
class Source:
    """The archive of a font."""

    name: str
    version: str
    address: str
    sha256: str
    # The files with one font each, and the variable ones with the places at which their letters are taken.
    fixed: tuple[str, ...]
    movable: Mapping[str, Sequence[Place]]
    licence: str = "SIL Open Font License 1.1"

    def list_programs(self, folder: Path) -> Iterator[bytes]:
        """Returns every font, and a variable one at each of its places."""
        archive = self._open(folder)
        yield from map(archive.read, self.fixed)
        for name, places in self.movable.items():
            for place in places:
                yield _fix(archive.read(name), place)

    def _open(self, folder: Path) -> ZipFile:
        """Opens the archive, if it is the expected one."""
        archive = (folder / self.address.rpartition("/")[2]).read_bytes()
        if sha256(archive).hexdigest() != self.sha256:
            message = f"The archive in {folder} is not the one of {self.address}"
            raise ValueError(message)
        return ZipFile(BytesIO(archive))


def _list_places(**others: float) -> tuple[Place, ...]:
    """Returns a place for each weight, with the same values of the other axes."""
    return tuple({"wght": weight, **others} for weight in WEIGHTS)


# Websites get the letters of a variable font at fixed places. Their outlines differ from those of the fixed fonts in
# rounding and in overlaps.
SOURCES = (
    Source(
        name="Inter",
        version="3.19",
        address="https://github.com/rsms/inter/releases/download/v3.19/Inter-3.19.zip",
        sha256="150ab6230d1762a57bebf35dfc04d606ff91598a31d785f7f100356ecdcc0032",
        fixed=tuple(f"Inter Hinted for Windows/Desktop/Inter-{style}.ttf" for style in STYLES),
        movable={
            "Inter Variable/Inter.ttf": (*_list_places(slnt=0), *_list_places(slnt=-10)),
            "Inter Variable/Single axis/Inter-roman.ttf": _list_places(),
            "Inter Variable/Single axis/Inter-italic.ttf": _list_places(),
        },
    ),
    Source(
        name="Inter",
        version="4.1",
        address="https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip",
        sha256="9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e",
        fixed=tuple(f"extras/ttf/Inter-{style}.ttf" for style in STYLES),
        movable={
            "InterVariable.ttf": _list_places(opsz=TEXT_SIZE),
            "InterVariable-Italic.ttf": _list_places(opsz=TEXT_SIZE),
        },
    ),
)


class KnownFont:
    """A font that says itself which letters its glyphs are."""

    def __init__(self, program: bytes) -> None:
        """Reads the table of its characters, and which glyphs it replaces by others."""
        self._program = TrueTypeProgram(program)
        self._letters: defaultdict[str, set[str]] = defaultdict(set)
        self._origins: defaultdict[str, set[str]] = defaultdict(set)
        font = self._program.font
        for table in font["cmap"].tables:
            if table.isUnicode():
                self._add_characters(table.cmap)
        for lookup in font["GSUB"].table.LookupList.Lookup:
            for part in lookup.SubTable:
                self._add_replacements(part.ExtSubTable if part.LookupType == WRAPPED else part)

    def list_outlines(self) -> Iterator[Known]:
        """Returns each outline with the letters that it may stand for."""
        for number, name in enumerate(self._program.font.getGlyphOrder()):
            outline = self._program.find_outline(number)
            letters = self._letters[name] or self._trace(number, name)
            if outline is not None and letters:
                yield outline, letters

    def _add_characters(self, characters: dict[int, str]) -> None:
        for code, name in characters.items():
            # A code for private use says nothing about the letter.
            if category(chr(code)) != PRIVATE_USE:
                self._letters[name].add(unify(chr(code)))

    def _add_replacements(self, table: Font) -> None:
        if table.LookupType == SINGLE:
            for name, replacement in table.mapping.items():
                self._origins[replacement].add(name)

    def _trace(self, number: int, name: str) -> set[str]:
        """Returns the letter in the name of a glyph without a character, and all letters that the font replaces by it."""
        named = self._program.find_letter(number)
        if named is None or len(named) != 1:
            return set()
        replaced = (self._letters[origin] for origin in self._origins[name])
        return {named}.union(*replaced)


def main(folder: Path) -> None:
    """Writes the data file."""
    # Letters outside ASCII are written as codes, because many of them look alike.
    fonts = [_describe(source, folder) for source in SOURCES]
    text = json.dumps(fonts, indent=2)
    DATA_FILE.write_text(f"{text}\n", "utf-8")


def _describe(source: Source, folder: Path) -> dict[str, object]:
    return {
        "name": source.name,
        "version": source.version,
        "address": source.address,
        "sha256": source.sha256,
        "licence": source.licence,
        "outlines": _collect(source.list_programs(folder)),
    }


def _fix(program: bytes, place: Place) -> bytes:
    """Returns a variable font at one place."""
    font = TrueTypeProgram(program).font
    instantiateVariableFont(font, place, inplace=True)
    fixed = BytesIO()
    # Saving it rounds the points to whole numbers, as in every font that is embedded.
    font.save(fixed)
    return fixed.getvalue()


def _collect(programs: Iterable[bytes]) -> dict[str, str]:
    """Returns the outlines of the wanted letters; the key has all letters that share them."""
    letters: defaultdict[str, set[str]] = defaultdict(set)
    for program in programs:
        for outline, found in KnownFont(program).list_outlines():
            letters[outline].update(found)
    outlines: defaultdict[str, list[str]] = defaultdict(list)
    for outline in sorted(letters):
        together = "".join(sorted(letters[outline]))
        if WANTED.search(together):
            outlines[together].append(outline)
    return {together: " ".join(outlines[together]) for together in sorted(outlines)}


if __name__ == "__main__":
    main(Path(sys.argv[1]))
