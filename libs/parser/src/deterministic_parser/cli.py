"""The command line, a thin adapter over the parse operation."""

import sys
from argparse import ArgumentParser
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from deterministic_parser.limits import DEFAULT_LIMITS
from deterministic_parser.parsing import parse_pdf
from deterministic_parser.result import serialize_result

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
    arguments = ArgumentParser(prog="deterministic-parser", description=__doc__)
    commands = arguments.add_subparsers(required=True, metavar="command")
    parse_command = commands.add_parser("parse", help="read a PDF and print the result as JSON")
    parse_command.add_argument("file", type=Path, help="the PDF")
    try:
        pdf = _read_file(arguments.parse_args().file)
    except OSError as error:
        arguments.error(f"cannot open the file: {error}")
    answer = parse_pdf(pdf)
    sys.stdout.buffer.write(f"{serialize_result(answer)}\n".encode())
    sys.exit(EXIT_CODES[answer.status])


def _read_file(path: Path) -> bytes:
    with path.open("rb") as pdf:
        # One byte over the limit is enough to refuse a huge file without loading it.
        return pdf.read(DEFAULT_LIMITS.max_bytes + 1)
