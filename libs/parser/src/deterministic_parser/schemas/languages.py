"""Reads the wordings of a schema version in other languages than English, which stand in `.po` files beside its code.

Import it only in a schema that has such files, because loading Babel takes time.
"""

from pathlib import Path
from typing import TYPE_CHECKING

from babel.messages.pofile import read_po

from deterministic_parser.schema import Label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from babel.messages.catalog import Catalog


class Languages:
    """The files of one schema version, one for each language, such as `de.po`.

    In a file, the context is the role of the label, and the message is its first English wording. A translation has
    one wording on each line. What a file does not have is only known in English; the tests refuse such a file.
    """

    def __init__(self, module_file: str) -> None:
        """Takes the `__file__` of a module in the folder of the version."""
        paths = Path(module_file).parent.glob("*.po")
        self._catalogs = list(map(_read_file, sorted(paths)))
        # Those that were made, so that the tests can compare the files with them.
        self.labels: list[Label] = []
        # The roles and the English words that a file need not have.
        self.optional: list[tuple[str, str]] = []

    def label(self, role: str, *wordings: str) -> Label:
        """Makes a label from its role and its English wordings, and adds those of the other languages behind them."""
        others = self._find(role, wordings[0])
        known = dict.fromkeys((*wordings, *others))
        label = Label(role, *known)
        self.labels.append(label)
        return label

    def list_words(self, role: str, first: str) -> Sequence[str]:
        """Lists the words of the other languages that the code needs beside the labels. A file may leave them out."""
        self.optional.append((role, first))
        return self._find(role, first)

    def _find(self, role: str, first: str) -> Sequence[str]:
        found: list[str] = []
        for catalog in self._catalogs:
            message = catalog.get(first, role)
            if message:
                found += str(message.string).splitlines()
        return found


def _read_file(path: Path) -> Catalog:
    with path.open(encoding="utf-8") as po_file:
        return read_po(po_file)
