"""What one file may cost."""

import sys
from dataclasses import dataclass

# Python cannot wait much longer than three weeks for a process.
LONGEST_SECONDS = 7 * 24 * 60 * 60


@dataclass(frozen=True)
class Limits:
    """The limits of one parse, which the caller may raise; a file over any of them is unreadable."""

    max_bytes: int = 10 * 1024 * 1024
    max_pages: int = 250
    max_seconds: float = 60
    # Enforced where the system can do it, which is Linux. More than the system can limit means its highest limit.
    max_memory_bytes: int = 1024 * 1024 * 1024

    def __post_init__(self) -> None:
        """Refuses values that no parse can work with."""
        if not 1 <= self.max_bytes <= sys.maxsize:
            message = f"max_bytes must be from 1 to {sys.maxsize}"
            raise ValueError(message)
        if not 0 < self.max_seconds <= LONGEST_SECONDS:
            message = f"max_seconds must be more than 0 and at most {LONGEST_SECONDS}"
            raise ValueError(message)
        for name, amount in (("max_pages", self.max_pages), ("max_memory_bytes", self.max_memory_bytes)):
            if amount < 1:
                message = f"{name} must be at least 1"
                raise ValueError(message)


DEFAULT_LIMITS = Limits()
