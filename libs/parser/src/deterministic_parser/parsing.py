"""The parse operation."""

import os
import pickle
import subprocess
import sys
from pathlib import Path

from deterministic_parser.library import SHIPPED_LIBRARY, SchemaLibrary
from deterministic_parser.limits import DEFAULT_LIMITS, Limits
from deterministic_parser.result import ParseResult, UnreadableFile, UnreadableReason

# Readers accept a header that starts anywhere in the first 1024 bytes.
HEADER_AREA = 1024


def parse_pdf(pdf: bytes, library: SchemaLibrary = SHIPPED_LIBRARY, limits: Limits = DEFAULT_LIMITS) -> ParseResult:
    """Reads a PDF with the schemas of a library.

    A file that cannot be read, or that no schema reads, is an ordinary result and not an exception. The work runs in
    a process of its own, because nothing else can stop native code that hangs or survive one that crashes.
    """
    reason = _find_obstacle(pdf, limits)
    if reason is not None:
        return UnreadableFile(reason=reason)
    return _read_in_process((pdf, library, limits.max_pages), limits.max_seconds)


def _find_obstacle(pdf: bytes, limits: Limits) -> UnreadableReason | None:
    if not pdf:
        return UnreadableReason.EMPTY
    if len(pdf) > limits.max_bytes:
        return UnreadableReason.TOO_LARGE
    if b"%PDF-" not in pdf[:HEADER_AREA]:
        return UnreadableReason.NOT_A_PDF
    return None


def _read_in_process(arguments: tuple[bytes, SchemaLibrary, int], max_seconds: float) -> ParseResult:
    try:
        process = subprocess.run(
            [sys.executable, "-P", "-c", "from deterministic_parser.worker import main; main()"],
            input=pickle.dumps(arguments),
            capture_output=True,
            check=True,
            env={**os.environ, "PYTHONPATH": _search_path()},
            timeout=max_seconds,
        )
    except subprocess.TimeoutExpired:
        return UnreadableFile(reason=UnreadableReason.TIMEOUT)
    except subprocess.CalledProcessError:
        return UnreadableFile(reason=UnreadableReason.CRASHED)
    answer: ParseResult = pickle.loads(process.stdout)  # noqa: S301 -- it comes from our own process
    return answer


def _search_path() -> str:
    """Lets the new process find the schemas where this one finds them; an empty entry is the current folder."""
    folders = [entry or str(Path.cwd()) for entry in sys.path]
    return os.pathsep.join(folders)
