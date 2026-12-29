"""Understands a free wording, such as a payment method, which can only be told from another text by its words."""

import re

from deterministic_parser.schemas.invoice.rounded_table.v0001.labels import LABELS

# Such as "bank card on delivery". A digit would be of another text, such as a date or an amount.
WORDS = re.compile(r"[^\W\d_](?:[^\W\d_]|[\s&,.()'/-])*")
# What happened to a payment or a parcel, as in "Refunded to bank card". It turns the meaning around.
CHANGED = (
    r"refund|revers|return|charge\W*back|dispute|cancel|denied|decline|reject|fail|pending|unpaid|\bpaid\b|\bvoid|expired"
    r"|\bnot\b|undelivered|\blost\b"
)
WORDINGS = tuple(wording for label in LABELS for wording in label.wordings)
KNOWN = tuple(wording.strip("(:") for wording in WORDINGS)
# "Total" or "VAT" can be a part of a name, but nobody has two words in common with a label.
PATTERNS = tuple(wording.replace(" ", r"\s+") for wording in KNOWN)
AT_START = "|".join(PATTERNS)
ANYWHERE = "|".join(pattern for pattern in PATTERNS if r"\s" in pattern)
KNOWN_LABEL = rf"^(?:{AT_START})(?!\w)|(?<!\w)(?:{ANYWHERE})(?!\w)"
NO_WORDING = re.compile(f"(?i){CHANGED}|{KNOWN_LABEL}")


def parse_words(text: str) -> str | None:
    """Understands a wording, which has no digit, no known label and no word that turns its meaning around."""
    is_doubtful = NO_WORDING.search(text) is not None
    return None if is_doubtful or not WORDS.fullmatch(text) else text
