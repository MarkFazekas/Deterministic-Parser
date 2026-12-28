"""The labels of a layout."""

from deterministic_parser.wording import simplify, squash


class Label:
    """What a label stands for, and the wordings of it that are known, in any language."""

    def __init__(self, role: str, *wordings: str) -> None:
        """Takes the role, such as "due date", and the known wordings; the role itself is not one of them."""
        self.role = role
        self.wordings = wordings
        self._simple = {simplify(wording) for wording in wordings}

    def is_known(self, wording: str) -> bool:
        """Tells whether a wording is one of the known ones."""
        return squash(wording) in {squash(known) for known in self.wordings}

    def resembles(self, wording: str) -> bool:
        """Tells whether a wording equals a known one apart from punctuation and upper and lower case."""
        return simplify(wording) in self._simple
