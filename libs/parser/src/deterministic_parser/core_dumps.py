"""Keeps the memory of a process, which holds a PDF, out of the crash reports of the system."""

import ctypes
from contextlib import suppress
from importlib import import_module

PR_SET_DUMPABLE = 4


def forbid_core_dumps() -> None:
    """Makes the system store nothing of this process if it crashes."""
    # Processes started from here inherit it. Linux takes 1, unlike 0, as "none" also where a program receives the dumps.
    # Windows does not have the module, and a system may not support the limit.
    with suppress(ImportError, ValueError, OSError):
        resource = import_module("resource")
        _, highest = resource.getrlimit(resource.RLIMIT_CORE)
        limit = 0 if highest == 0 else 1
        resource.setrlimit(resource.RLIMIT_CORE, (limit, limit))
    # On Linux it holds whatever the limit is. Other systems do not have the call.
    with suppress(AttributeError, OSError, TypeError):
        ctypes.CDLL(None).prctl(PR_SET_DUMPABLE, 0, 0, 0, 0)
