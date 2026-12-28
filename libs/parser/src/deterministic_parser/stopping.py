"""Ends a parse before its time."""

from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from subprocess import Popen


class ParseStoppedError(Exception):
    """The caller stopped the parse, so there is no result."""


class ParseStopper:
    """Stops one parse from another thread."""

    def __init__(self) -> None:
        """Belongs to no parse yet."""
        self._lock = Lock()
        self._process: Popen[bytes] | None = None
        self._is_stopped = False

    @property
    def is_stopped(self) -> bool:
        """Tells whether somebody stopped the parse."""
        return self._is_stopped

    def stop(self) -> None:
        """Ends the parse at once, or as soon as it starts."""
        with self._lock:
            self._is_stopped = True
            self._kill()

    def watch(self, process: Popen[bytes]) -> None:
        """Takes the process to end."""
        with self._lock:
            self._process = process
            if self._is_stopped:
                self._kill()

    def _kill(self) -> None:
        if self._process is not None:
            # Does nothing if the process has ended.
            self._process.kill()
