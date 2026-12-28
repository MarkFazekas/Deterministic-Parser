"""The process in which one PDF is read: its task on the standard input, the result on the standard output."""

import os
import pickle
import sys
from contextlib import suppress
from importlib import import_module
from math import ceil
from typing import TYPE_CHECKING

from deterministic_parser.core_dumps import forbid_core_dumps
from deterministic_parser.engine import read_pdf
from deterministic_parser.result import ParseResult, UnreadableFile, UnreadableReason

if TYPE_CHECKING:
    from types import ModuleType

    from deterministic_parser.limits import Limits

STDOUT = 1
STDERR = 2
# The caller stops a slow process first; this only ends one whose caller is gone.
EXTRA_SECONDS = 2


def main() -> None:
    """Reads one PDF."""
    forbid_core_dumps()
    answer_file = os.fdopen(os.dup(STDOUT), "wb")
    # Whatever else is written to the standard output, also by native code, would damage the answer.
    os.dup2(STDERR, STDOUT)
    limits = pickle.load(sys.stdin.buffer)  # noqa: S301 -- it comes from our own process
    _limit_process(limits)
    try:
        answer = _read_task(limits)
    except MemoryError:
        answer = UnreadableFile(reason=UnreadableReason.TOO_MUCH_MEMORY)
    with answer_file:
        pickle.dump(answer, answer_file)


def _read_task(limits: Limits) -> ParseResult:
    pdf, library = pickle.load(sys.stdin.buffer)  # noqa: S301 -- it comes from our own process
    return read_pdf(pdf, library, limits)


def _limit_process(limits: Limits) -> None:
    cpu_seconds = ceil(limits.max_seconds) + EXTRA_SECONDS
    # Windows does not have the module.
    with suppress(ImportError):
        resource = import_module("resource")
        _set_limit(resource, resource.RLIMIT_CPU, cpu_seconds)
        _set_limit(resource, resource.RLIMIT_AS, limits.max_memory_bytes)


def _set_limit(resource: ModuleType, kind: int, amount: int) -> None:
    # A system may not support a limit.
    with suppress(ValueError, OSError):
        _, highest = resource.getrlimit(kind)
        largest = sys.maxsize if highest == resource.RLIM_INFINITY else highest
        limit = highest if amount > largest else amount
        resource.setrlimit(kind, (limit, limit))
