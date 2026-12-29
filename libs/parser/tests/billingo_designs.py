"""Reads made-up documents of one design of Invoice / billingo, and tells what became of them."""

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, ClassVar, Protocol

from checks import parse_as
from deterministic_parser import SHIPPED_LIBRARY, Complete, Incomplete, UnknownLayout, parse_pdf

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence
    from dataclasses import Field

    from made_billingo import Lines, MadeRow

    type Fields = dict[str, Field[Any]]

    class MadeDocument(Protocol):
        """What the made-up documents of all designs have."""

        __dataclass_fields__: ClassVar[Fields]

        @property
        def buyer_address(self) -> Lines:
            """The lines of the address, without a tax number in some designs."""

        @property
        def rows(self) -> Sequence[MadeRow | str]:
            """The rows of the table, and its page breaks."""


@dataclass(frozen=True)
class Reader[Made: MadeDocument]:
    """The plain document of a design, and what the tests do with it."""

    plain: Made
    make: Callable[[Made], bytes]

    @property
    def row(self) -> MadeRow:
        """The first row of the plain document."""
        first = self.plain.rows[0]
        assert not isinstance(first, str)
        return first

    def vary(self, **changes: Any) -> Made:  # noqa: ANN401 -- the fields have different types
        """Changes some fields of the plain document."""
        return replace(self.plain, **changes)

    def vary_row(self, **changes: Any) -> Made:  # noqa: ANN401 -- the fields have different types
        """Changes some cells of the first row."""
        rows = list(self.plain.rows)
        rows[0] = replace(self.row, **changes)
        return self.vary(rows=tuple(rows))

    def change_number(self, place: int, printed: str) -> Lines:
        """Changes one of the numbers of the first row."""
        numbers = list(self.row.numbers)
        numbers[place] = printed
        return tuple(numbers)

    def read_complete(self, made: Made) -> Complete:
        """Reads a document that is complete."""
        return parse_as(Complete, self.make(made), SHIPPED_LIBRARY)

    def read_fields(self, made: Made) -> dict[str, Any]:
        """Returns the data of a complete parse as it is in the JSON, without the empty fields."""
        return self.read_complete(made).data.model_dump(mode="json", exclude_none=True)

    def list_warnings(self, made: Made) -> list[str]:
        """Returns the codes of the warnings about a complete document."""
        return [warning.code for warning in self.read_complete(made).warnings]

    def read_incomplete(self, made: Made) -> Incomplete:
        """Reads a document that is not complete."""
        return parse_as(Incomplete, self.make(made), SHIPPED_LIBRARY)

    def list_leftovers(self, made: Made) -> list[str]:
        """Returns the texts that are left over."""
        return [leftover.text for leftover in self.read_incomplete(made).leftovers]

    def is_unknown(self, made: Made) -> bool:
        """Tells whether no schema reads the document, which is as safe as a leftover."""
        return isinstance(parse_pdf(self.make(made), SHIPPED_LIBRARY), UnknownLayout)
