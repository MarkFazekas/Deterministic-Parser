"""What a schema works with while it reads a document."""

from datetime import date, time
from decimal import Decimal
from functools import cached_property
from typing import TYPE_CHECKING, overload

from deterministic_parser.result import ParseWarning, VariableText
from deterministic_parser.text import SchemaError

if TYPE_CHECKING:
    from collections.abc import Callable

    from deterministic_parser.claims import Claimable, LaidOutDocument, Progress
    from deterministic_parser.extraction import FilledField
    from deterministic_parser.label import Label
    from deterministic_parser.text import Text

# No float, because it cannot hold most decimal amounts exactly.
Storable = str | int | Decimal | date | time


class Fields:
    """The data of a document, or of one row in it."""

    def __init__(self, progress: Progress, stored: dict[str, object]) -> None:
        """Is called by the engine only; a schema gets it from `document.data` and `add_row`."""
        self._progress = progress
        self._stored = stored

    @overload
    def read(self, name: str, *parts: Claimable | None) -> str | None: ...

    @overload
    def read[Converted: Storable](
        self,
        name: str,
        *parts: Claimable | None,
        convert: Callable[[str], Converted],
    ) -> Converted | None: ...

    def read(
        self,
        name: str,
        *parts: Claimable | None,
        convert: Callable[[str], Storable] = str,
    ) -> Storable | None:
        """Claims characters as data and stores them in a field of the output model.

        Several parts, such as those of a text that continues on the next page, are joined with a line break. If no
        part has a character, the field stays empty. Returns what was stored.
        """
        found = [part for part in parts if part]
        if not found:
            return None
        answer = convert("\n".join(part.text for part in found))
        self._check(name, answer)
        self._progress.claim(found)
        self._stored[name] = answer
        return answer

    def derive(self, name: str, answer: Storable) -> None:
        """Stores something that follows from other text and has no characters of its own, such as a currency code."""
        self._check(name, answer)
        self._stored[name] = answer

    def add_row(self, name: str) -> Fields:
        """Adds a row to a field that is a list, and returns the row to be read."""
        rows = self._stored.setdefault(name, [])
        if not isinstance(rows, list):
            message = f'The field "{name}" is not a list of rows'
            raise SchemaError(message)
        row: dict[str, object] = {}
        rows.append(row)
        return Fields(self._progress, row)

    def _check(self, name: str, answer: object) -> None:
        if name in self._stored:
            message = f'The field "{name}" is read twice'
            raise SchemaError(message)
        if not isinstance(answer, Storable):
            message = f'The field "{name}" cannot hold a {type(answer).__name__}'
            raise SchemaError(message)


class Document:
    """A document that one schema reads.

    The schema accounts for every visible character by claiming it once: as data, as a label, as fixed text or as
    variable text. What it does not claim is reported as a leftover, so it never has to handle the unexpected.
    """

    def __init__(self, laid_out: LaidOutDocument, progress: Progress) -> None:
        """Is called by the engine only."""
        self.data = Fields(progress, progress.fields)
        self._laid_out = laid_out
        self._progress = progress

    @cached_property
    def pages(self) -> tuple[Text, ...]:
        """The visible text of each page."""
        page_count = len(self._laid_out.extracted.pages)
        return tuple(map(self._laid_out.select_page, range(page_count)))

    def label(self, text: Text | None, label: Label) -> bool:
        """Claims a label whose place does not say for certain what it is.

        Only a known wording is accepted. Any other text stays a leftover, and the answer is false.
        """
        if not text or not label.is_known(text.text):
            return False
        self._progress.claim([text])
        return True

    def label_by_place(self, text: Text | None, label: Label) -> bool:
        """Claims a label whose place, or another certain signal, says what it is.

        Any wording is accepted; one that is not known causes a warning. The answer is false if there is no text.
        """
        if not text:
            return False
        self._progress.claim([text])
        if not label.is_known(text.text):
            warning = ParseWarning(
                code="unknown_label",
                message=f'"{text.text}" is not a known wording of the label "{label.role}"; its place says what it is.',
                page=text.page,
                label=label.role,
                text=text.text,
                box=text.box,
            )
            self._progress.warnings.append(warning)
        return True

    def fixed_text(self, region: Text, wording: str) -> bool:
        """Claims the first place in a region with a text that is the same in every document of the layout.

        If the region does not have this text, nothing is claimed and the answer is false.
        """
        found = region.find_words(wording)
        if found is None:
            return False
        self._progress.claim([found])
        return True

    def variable_text(self, name: str, *texts: Text | None) -> None:
        """Claims text that is no data but may differ between documents, such as a legal notice, and returns it."""
        found = [text for text in texts if text]
        if found:
            self._progress.claim(found)
            joined = "\n".join(text.text for text in found)
            self._progress.variable_texts.append(VariableText(name=name, text=joined))

    def form_field(self, name: str) -> FilledField | None:
        """Finds a filled form field by its name; `data.read` claims it like a text."""
        filled = self._laid_out.extracted.form_fields
        return next((field for field in filled if field.name == name), None)

    def warn(self, code: str, message: str, page: int | None = None) -> None:
        """Adds a warning for the user, such as amounts that do not add up; it does not prevent a success."""
        warning = ParseWarning(code=code, message=message, page=page)
        self._progress.warnings.append(warning)
