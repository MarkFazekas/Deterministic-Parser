"""The parse operation."""

import pickle
import subprocess
import sys

from deterministic_parser.library import SHIPPED_LIBRARY, SchemaLibrary
from deterministic_parser.limits import DEFAULT_LIMITS, Limits
from deterministic_parser.result import ParseResult, UnreadableFile, UnreadableReason

# Readers accept a header that starts anywhere in the first 1024 bytes.
HEADER_AREA = 1024
START_WORKER = """
import pickle, sys
sys.path[:] = pickle.load(sys.stdin.buffer)
from deterministic_parser.worker import main
main()
"""


def parse_pdf(pdf: bytes, library: SchemaLibrary = SHIPPED_LIBRARY, limits: Limits = DEFAULT_LIMITS) -> ParseResult:
    """Reads a PDF with the schemas of a library.

    A file that cannot be read, or that no schema reads, is an ordinary result and not an exception. The work runs in
    a process of its own, because nothing else can stop native code that hangs or survive one that crashes.
    """
    reason = _find_obstacle(pdf, limits)
    if reason is not None:
        return UnreadableFile(reason=reason)
    return _read_in_process(pdf, library, limits)


def _find_obstacle(pdf: bytes, limits: Limits) -> UnreadableReason | None:
    if not pdf:
        return UnreadableReason.EMPTY
    if len(pdf) > limits.max_bytes:
        return UnreadableReason.TOO_LARGE
    if b"%PDF-" not in pdf[:HEADER_AREA]:
        return UnreadableReason.NOT_A_PDF
    return None


def _read_in_process(pdf: bytes, library: SchemaLibrary, limits: Limits) -> ParseResult:
    # The new process must find the schemas where this one finds them.
    task = [sys.path, limits, (pdf, library)]
    try:
        process = subprocess.run(  # noqa: S603 -- the command is fixed, and the file arrives as input only
            [sys.executable, "-P", "-c", START_WORKER],
            input=b"".join(pickle.dumps(part) for part in task),
            capture_output=True,
            check=True,
            timeout=limits.max_seconds,
        )
    except subprocess.TimeoutExpired:
        return UnreadableFile(reason=UnreadableReason.TIMEOUT)
    except subprocess.CalledProcessError:
        return UnreadableFile(reason=UnreadableReason.CRASHED)
    return _load_answer(process.stdout)


def _load_answer(output: bytes) -> ParseResult:
    try:
        answer: ParseResult = pickle.loads(output)  # noqa: S301 -- it comes from our own process
    except Exception:  # noqa: BLE001 -- pickle raises anything when the process ended without its answer
        return UnreadableFile(reason=UnreadableReason.CRASHED)
    return answer
