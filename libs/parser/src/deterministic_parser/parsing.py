"""The parse operation."""

import pickle
import subprocess
import sys

from deterministic_parser.library import SHIPPED_LIBRARY, SchemaLibrary
from deterministic_parser.limits import DEFAULT_LIMITS, Limits
from deterministic_parser.result import ParseResult, UnreadableFile, UnreadableReason
from deterministic_parser.stopping import ParseStoppedError, ParseStopper

# Readers accept a header that starts anywhere in the first 1024 bytes.
HEADER_AREA = 1024
START_WORKER = """
import pickle, sys
sys.path[:] = pickle.load(sys.stdin.buffer)
from deterministic_parser.worker import main
main()
"""


def parse_pdf(
    pdf: bytes,
    library: SchemaLibrary = SHIPPED_LIBRARY,
    limits: Limits = DEFAULT_LIMITS,
    stopper: ParseStopper | None = None,
) -> ParseResult:
    """Reads a PDF with the schemas of a library.

    A file that cannot be read, or that no schema reads, is an ordinary result and not an exception. The work runs in
    a process of its own, because nothing else can stop native code that hangs or survive one that crashes. With a
    `stopper`, another thread can end the parse, which then raises `ParseStoppedError`.
    """
    reason = _find_obstacle(pdf, limits)
    if reason is not None:
        return UnreadableFile(reason=reason)
    # The new process must find the schemas where this one finds them.
    parts = [sys.path, limits, (pdf, library)]
    task = b"".join(pickle.dumps(part) for part in parts)
    return _read_in_process(task, limits.max_seconds, stopper or ParseStopper())


def _find_obstacle(pdf: bytes, limits: Limits) -> UnreadableReason | None:
    if not pdf:
        return UnreadableReason.EMPTY
    if len(pdf) > limits.max_bytes:
        return UnreadableReason.TOO_LARGE
    if b"%PDF-" not in pdf[:HEADER_AREA]:
        return UnreadableReason.NOT_A_PDF
    return None


def _read_in_process(task: bytes, max_seconds: float, stopper: ParseStopper) -> ParseResult:
    command = [sys.executable, "-P", "-c", START_WORKER]
    pipe = subprocess.PIPE
    # The command is fixed, and the file arrives as input only.
    with subprocess.Popen(command, stdin=pipe, stdout=pipe, stderr=pipe) as process:  # noqa: S603 -- see above
        stopper.watch(process)
        try:
            output, _ = process.communicate(task, max_seconds)
        except subprocess.TimeoutExpired:
            return UnreadableFile(reason=UnreadableReason.TIMEOUT)
        finally:
            # Does nothing if the process has ended.
            process.kill()
        has_crashed = process.returncode != 0
    if stopper.is_stopped:
        raise ParseStoppedError
    return UnreadableFile(reason=UnreadableReason.CRASHED) if has_crashed else _load_answer(output)


def _load_answer(output: bytes) -> ParseResult:
    try:
        answer: ParseResult = pickle.loads(output)  # noqa: S301 -- it comes from our own process
    except Exception:  # noqa: BLE001 -- pickle raises anything when the process ended without its answer
        return UnreadableFile(reason=UnreadableReason.CRASHED)
    return answer
