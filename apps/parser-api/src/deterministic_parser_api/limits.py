"""The limits that a request asks for, and the maximum that the service allows."""

from deterministic_parser import DEFAULT_LIMITS, Limits
from pydantic import BaseModel, ConfigDict, Field

MEGABYTE = 1024 * 1024


class LimitExceededError(Exception):
    """A request asks for more than the maximum."""


class RequestedLimits(BaseModel):
    """The limits of one file, in the units of the command line.

    A default is lower where the service was started with a lower maximum.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    max_megabytes: int = Field(default=DEFAULT_LIMITS.max_bytes // MEGABYTE, ge=1, description="Size of the PDF")
    max_pages: int = Field(default=DEFAULT_LIMITS.max_pages, ge=1, description="Number of pages")
    max_seconds: int = Field(
        default=int(DEFAULT_LIMITS.max_seconds),
        ge=1,
        description="Time for reading the PDF; waiting for other files does not count",
    )
    max_memory_megabytes: int = Field(
        default=DEFAULT_LIMITS.max_memory_bytes // MEGABYTE,
        ge=1,
        description="Memory for reading the PDF",
    )

    def to_limits(self) -> Limits:
        """Converts to the limits of the parser, which refuse what no parse can work with."""
        return Limits(
            max_bytes=self.max_megabytes * MEGABYTE,
            max_pages=self.max_pages,
            max_seconds=self.max_seconds,
            max_memory_bytes=self.max_memory_megabytes * MEGABYTE,
        )

    def fit_into(self, maximum: RequestedLimits) -> Limits:
        """Lowers a default to the maximum, but refuses a higher limit that the request names."""
        highest = maximum.model_dump()
        for name in self.model_fields_set:
            if getattr(self, name) > highest[name]:
                message = f"{name} must be at most {highest[name]}, the maximum of this service"
                raise LimitExceededError(message)
        fitting = {name: min(amount, highest[name]) for name, amount in self.model_dump().items()}
        return RequestedLimits(**fitting).to_limits()
