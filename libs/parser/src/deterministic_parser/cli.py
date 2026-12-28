"""The command line, a thin adapter over the parse operation."""

import sys
from argparse import ArgumentParser
from functools import partial
from itertools import islice
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING

from deterministic_parser.limits import DEFAULT_LIMITS, Limits
from deterministic_parser.parsing import parse_pdf
from deterministic_parser.result import serialize_result

if TYPE_CHECKING:
    from argparse import Namespace
    from collections.abc import Mapping

MEGABYTE = 1024 * 1024
# 1 stays free, because Python itself uses it for a crash, and argparse uses 2 for a wrong call.
EXIT_CODES: Mapping[str, int] = MappingProxyType(
    {
        "complete": 0,
        "incomplete": 3,
        "ambiguous": 4,
        "unknown_layout": 5,
        "no_readable_text": 6,
        "unreadable_file": 7,
    },
)


def main() -> None:
    """Runs the command and exits with the code of its result."""
    parser = _create_parser()
    options = parser.parse_args()
    try:
        limits = _read_limits(options)
    except ValueError as error:
        parser.error(str(error))
    try:
        pdf = _read_file(options.file, limits)
    except OSError as error:
        parser.error(f"cannot open the file: {error}")
    answer = parse_pdf(pdf, limits=limits)
    sys.stdout.buffer.write(f"{serialize_result(answer)}\n".encode())
    sys.exit(EXIT_CODES[answer.status])


def _create_parser() -> ArgumentParser:
    parser = ArgumentParser(prog="deterministic-parser", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")
    command = commands.add_parser("parse", help="read a PDF and print the result as JSON")
    command.add_argument("file", type=Path, help="the PDF")
    limits = {
        "--max-megabytes": DEFAULT_LIMITS.max_bytes // MEGABYTE,
        "--max-pages": DEFAULT_LIMITS.max_pages,
        "--max-seconds": DEFAULT_LIMITS.max_seconds,
        "--max-memory-megabytes": DEFAULT_LIMITS.max_memory_bytes // MEGABYTE,
    }
    for name, default in limits.items():
        description = f"default: {default}"
        command.add_argument(name, type=int, default=default, metavar="N", help=description)
    return parser


def _read_limits(options: Namespace) -> Limits:
    return Limits(
        max_bytes=options.max_megabytes * MEGABYTE,
        max_pages=options.max_pages,
        max_seconds=options.max_seconds,
        max_memory_bytes=options.max_memory_megabytes * MEGABYTE,
    )


def _read_file(path: Path, limits: Limits) -> bytes:
    with path.open("rb") as pdf:
        # One part over the limit is enough to refuse a huge file without loading it. A single read would reserve
        # memory for the whole limit.
        parts = iter(partial(pdf.read, MEGABYTE), b"")
        return b"".join(islice(parts, limits.max_bytes // MEGABYTE + 1))
