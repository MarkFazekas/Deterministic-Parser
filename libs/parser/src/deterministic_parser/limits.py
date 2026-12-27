"""What one file may cost."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    """The limits of one parse; a file over any of them is unreadable."""

    max_bytes: int = 10 * 1024 * 1024
    max_pages: int = 100
    max_seconds: float = 30
    # Enforced where the system can do it, which is Linux.
    max_memory_bytes: int = 1024 * 1024 * 1024


DEFAULT_LIMITS = Limits()
