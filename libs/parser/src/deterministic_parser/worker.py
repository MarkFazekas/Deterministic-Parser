"""The process in which one PDF is read: the arguments on the standard input, the result on the standard output."""

import pickle
import sys
from contextlib import redirect_stdout

from deterministic_parser.engine import read_pdf


def main() -> None:
    """Reads one PDF."""
    arguments = pickle.load(sys.stdin.buffer)  # noqa: S301 -- it comes from our own process
    # A stray print would damage the answer.
    with redirect_stdout(sys.stderr):
        answer = read_pdf(*arguments)
    pickle.dump(answer, sys.stdout.buffer)
