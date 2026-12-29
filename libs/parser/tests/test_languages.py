"""Checks every file with the wordings of another language, so that a wrong one fails here and not at a document.

It needs no code for a new language or a new schema.
"""

import re
from importlib import import_module
from io import StringIO
from pathlib import Path
from typing import TYPE_CHECKING

import deterministic_parser
import pytest
from babel import Locale
from babel.messages.pofile import PoFileError, read_po
from deterministic_parser.schemas.languages import Languages

if TYPE_CHECKING:
    from collections.abc import Collection, Iterator

    from babel.messages.catalog import Message
    from deterministic_parser.schema import Label

PACKAGE = Path(deterministic_parser.__file__).parent
FILES = tuple(sorted(PACKAGE.rglob("*.po")))
HEADER = r"""
msgid ""
msgstr ""
"Language: fr\n"

"""
TOTAL = """
msgctxt "total"
msgid "Total"
msgstr "Somme"
"""
TWICE = f"{TOTAL}{TOTAL}"


def find_labels(path: Path) -> list[Label]:
    """Finds the labels of the schema version in whose folder a file is."""
    folder = path.parent.relative_to(PACKAGE.parent)
    package = ".".join(folder.parts)
    # It imports all modules that make labels.
    import_module(f"{package}.schema")
    languages: Languages = import_module(f"{package}.labels").LANGUAGES
    return languages.labels


def list_mistakes(language: str, written: str, labels: Collection[Label]) -> list[str]:
    """Lists what is wrong in a file."""
    try:
        catalog = read_po(StringIO(written), abort_invalid=True)
    except PoFileError as error:
        return [f"not readable: {error}"]
    messages = [message for message in catalog if message.id]
    mistakes = [mistake for message in messages for mistake in list_message_mistakes(message)]
    if catalog.locale != Locale.parse(language):
        mistakes.append("the header has another language than the name of the file")
    if catalog.fuzzy:
        mistakes.append("the header is fuzzy")
    if catalog.obsolete:
        mistakes.append("a message is commented out")
    # Babel keeps the first one of two equal messages and says nothing.
    _, *entries = re.findall(r"(?m)^\s*msgid\s", written)
    if len(entries) > len(messages):
        mistakes.append("a message is there twice")
    wanted = {(label.role, label.wordings[0]) for label in labels}
    found = {(message.context, message.id) for message in messages}
    missing = [f"missing: {key}" for key in wanted - found]
    unknown = [f"not in the schema: {key}" for key in found - wanted]
    return [*mistakes, *missing, *unknown]


def list_message_mistakes(message: Message) -> Iterator[str]:
    if message.fuzzy:
        yield f"fuzzy: {message.id}"
    if not isinstance(message.string, str):
        yield f"with a plural: {message.id}"
        return
    wordings = message.string.split("\n")
    if any(re.fullmatch(r"\S|\S.*\S", wording) is None for wording in wordings):
        yield f"empty, or with a space at an end: {message.id}"
    if len(set(wordings)) < len(wordings):
        yield f"a wording twice: {message.id}"


@pytest.mark.parametrize("path", FILES, ids=str)
def test_file_fits_its_schema(path: Path) -> None:
    written = path.read_text(encoding="utf-8")

    assert list_mistakes(path.stem, written, find_labels(path)) == []


@pytest.mark.parametrize(
    ("part", "changed", "mistake"),
    [
        (TOTAL, "", "missing: ('total', 'Total')"),
        (TOTAL, TWICE, "a message is there twice"),
        ('"total"', '"net sum"', "not in the schema: ('net sum', 'Total')"),
        ('msgctxt "total"', "", "not in the schema: (None, 'Total')"),
        ("Somme", "", "empty, or with a space at an end: Total"),
        ("Somme", r"Somme\n", "empty, or with a space at an end: Total"),
        ("Somme", r"Somme\nSomme", "a wording twice: Total"),
        ("msgctxt", "#, fuzzy\nmsgctxt", "fuzzy: Total"),
        (HEADER, f"#, fuzzy{HEADER}", "the header is fuzzy"),
        (HEADER, f'{HEADER}#~ msgid "Sum"\n#~ msgstr "Grand total"\n', "a message is commented out"),
        ("Language: fr", "Language: it", "the header has another language than the name of the file"),
        ('msgstr "Somme"', 'message "Somme"', "not readable"),
        ('msgstr "Somme"', 'msgid_plural "Totals"\nmsgstr[0] "Somme"', "with a plural: ('Total', 'Totals')"),
    ],
)
def test_wrong_file_is_noticed(tmp_path: Path, part: str, changed: str, mistake: str) -> None:
    languages = Languages(str(tmp_path / "labels.py"))
    labels = [languages.label("total", "Total")]
    written = f"{HEADER}{TOTAL}"

    assert list_mistakes("fr", written, labels) == []
    mistakes = list_mistakes("fr", written.replace(part, changed), labels)
    assert any(found.startswith(mistake) for found in mistakes)


def test_label_has_the_wordings_of_all_languages(tmp_path: Path) -> None:
    french = TOTAL.replace("Somme", r"Somme\nGrand total")
    italian = TOTAL.replace("Somme", r"Summa\nTotal")
    (tmp_path / "fr.po").write_text(HEADER + french, encoding="utf-8")
    (tmp_path / "it.po").write_text(HEADER + italian, encoding="utf-8")
    languages = Languages(str(tmp_path / "labels.py"))
    total = languages.label("total", "Total", "Total:")

    assert total.wordings == ("Total", "Total:", "Somme", "Grand total", "Summa")
    assert languages.label("net sum", "Total").wordings == ("Total",)
