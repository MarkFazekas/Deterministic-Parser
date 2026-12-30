"""What a schema works with while it reads a document."""

from datetime import date, time
from decimal import Decimal, InvalidOperation
from functools import cached_property
from operator import attrgetter
from typing import TYPE_CHECKING, overload

from deterministic_parser.labelled import split_label
from deterministic_parser.result import ParseWarning, VariableText
from deterministic_parser.text import SchemaError
from deterministic_parser.wording import WordingSet, squash

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Sequence

    from deterministic_parser.claims import Claimable, LaidOutDocument, Progress
    from deterministic_parser.extraction import FilledField
    from deterministic_parser.label import Label
    from deterministic_parser.labelled import Labelled
    from deterministic_parser.text import Text

    Place = int | Text | None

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
        convert: Callable[[str], Converted | None],
    ) -> Converted | None: ...

    def read(
        self,
        name: str,
        *parts: Claimable | None,
        convert: Callable[[str], Storable | None] = str,
    ) -> Storable | None:
        """Claims characters as data and stores them in a field of the output model.

        Several parts, such as those of a text that continues on the next page, are joined with a line break. If no
        part has a character, the field stays empty. If the text cannot be converted, which `convert` tells by nothing
        or an error such as those of `Decimal` and `date`, the text stays a leftover. Returns what was stored.
        """
        found = [part for part in parts if part]
        text = "\n".join(part.text for part in found)
        answer = _convert(text, convert) if text else None
        if answer is None:
            return None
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


class Document:  # noqa: WPS214 -- it has everything that a schema can do with a document
    """A document that one schema reads.

    The schema accounts for every visible character by claiming it once: as data, as a label, as fixed text or as
    variable text. What it does not claim is reported as a leftover, so it never has to handle the unexpected.
    """

    def __init__(self, laid_out: LaidOutDocument, progress: Progress, labels: Sequence[Label]) -> None:
        """Is called by the engine only."""
        self._labels = labels
        self.data = Fields(progress, progress.fields)
        self._laid_out = laid_out
        self._progress = progress

    @property
    def labels(self) -> Sequence[Label]:
        """All labels of the schema."""
        return self._labels

    @cached_property
    def pages(self) -> tuple[Text, ...]:
        """The visible text of each page."""
        page_count = len(self._laid_out.extracted.pages)
        return tuple(map(self._laid_out.select_page, range(page_count)))

    def label(self, text: Text | None, label: Label) -> bool:
        """Claims a label whose place does not say for certain what it is.

        Only a known wording is accepted. Any other text stays a leftover, and the answer is false.
        """
        self._check_label(label)
        if not text or not label.is_known(text.text):
            return False
        self._progress.claim([text])
        return True

    def label_by_place(self, text: Text | None, label: Label) -> bool:
        """Claims a label whose place, or another certain signal, says what it is.

        Any wording is accepted, except for one that is known for another label of the schema: then the document is not
        what the schema expects, so the text stays a leftover. Any other unknown wording causes a warning. The answer
        tells whether the label was accepted; if not, do not read the text that belongs to it.
        """
        self._check_label(label)
        if not text or self._is_other_label(text.text, label):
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

    def is_foreign(self, printed: Iterable[Text]) -> bool:
        """Tells whether the document is in a language that the schema does not know.

        Give it every text of the whole document that may be a label, except for a part whose labels never change with
        the language. A single one that starts with a known wording, such as "VAT ID: 17", is enough for a known
        language, and then an unknown wording means something else, such as a late fee. A word that is the same in
        several languages, such as "Description", tells nothing. Without any text the answer is false.
        """
        wordings = {text.text for text in printed if text}
        telling = WordingSet(wording for label in self.labels for wording in label.telling)
        return bool(wordings) and not any(map(telling.starts, wordings))

    def split_label(self, line: Text, *labels: Label) -> Labelled | None:
        """Splits a line such as "VAT ID: 17" into its label and the value, if it starts with one of the labels.

        The label still has to be claimed. The value is missing if it is not certain where it ends: if any label of the
        schema follows, in upper or lower case, or a word with a colon that may be an unknown one, or if a wide gap or
        `is_single` tells that there is more than one text. Reading a missing value stores nothing, and its characters
        stay leftovers.
        """
        for label in labels:
            self._check_label(label)
        return split_label(line, labels, self.labels)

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

    def invisible_text(self, name: str, wording: str) -> None:
        """Returns a sentence that the program behind the layout hides in its files, as text that is no data.

        On a page without other invisible text it replaces the warning `invisible_text`, which would come with every
        file. If anything else on the page cannot be seen, nothing changes.
        """
        wanted = squash(wording)
        pages = filter(attrgetter("invisible_text"), self._laid_out.extracted.pages)
        # Only the pages with this sentence, because a schema can ask for several ones.
        found = {page.number for page in pages if squash(page.invisible_text) == wanted}
        if found:
            self._progress.known_invisible |= found
            self._progress.variable_texts.append(VariableText(name=name, text=wording))

    def form_field(self, name: str) -> FilledField | None:
        """Finds a filled form field by its name; `data.read` claims it like a text."""
        filled = self._laid_out.extracted.form_fields
        return next((field for field in filled if field.name == name), None)

    def warn(self, code: str, message: str, place: Place = None) -> None:
        """Adds a warning for the user, such as amounts that do not add up; it does not prevent a success.

        The place is the number of a page, or a printed text, which the warning then repeats.
        """
        if place is None or isinstance(place, int):
            warning = ParseWarning(code=code, message=message, page=place)
        else:
            warning = ParseWarning(
                code=code,
                message=message,
                page=place.page,
                text=place.text,
                box=place.box,
            )
        self._progress.warnings.append(warning)

    def _check_label(self, label: Label) -> None:
        if label not in self.labels:
            message = f'The label "{label.role}" is missing in the labels of the schema'
            raise SchemaError(message)

    def _is_other_label(self, wording: str, label: Label) -> bool:
        if label.resembles(wording):
            return False
        return any(other.resembles(wording) for other in self.labels)


def _convert[Converted](text: str, convert: Callable[[str], Converted]) -> Converted | None:
    try:
        return convert(text)
    except ValueError, InvalidOperation:
        return None
