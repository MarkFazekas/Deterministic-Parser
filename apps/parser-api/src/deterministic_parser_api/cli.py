"""The command of the service, a program of its own, so that the parser needs no web framework."""

import json
import sys
from argparse import ArgumentParser, ArgumentTypeError
from typing import TYPE_CHECKING

from pydantic_core import Url

from deterministic_parser_api.callers import KNOWN_ORIGINS, CallerCheck
from deterministic_parser_api.endpoints import create_service
from deterministic_parser_api.limits import RequestedLimits
from deterministic_parser_api.server import listen, serve

if TYPE_CHECKING:
    from argparse import Namespace

DEFAULT_MAXIMUM = RequestedLimits()
DEFAULT_PORTS = frozenset((("http", 80), ("https", 443)))
HIGHEST_PORT = 65535


def main() -> None:
    """Runs the command."""
    parser = _create_parser()
    options = parser.parse_args()
    if options.command == "openapi":
        document = json.dumps(create_service(DEFAULT_MAXIMUM).openapi(), indent=2, ensure_ascii=False)
        sys.stdout.buffer.write(f"{document}\n".encode())
        return
    try:
        maximum = _read_maximum(options)
    except ValueError as error:
        parser.error(str(error))
    try:
        listener = listen(options.host, options.port)
    except OSError as error:
        parser.error(f"cannot listen on {options.host}, port {options.port}: {error}")
    service = CallerCheck(create_service(maximum), options.host, KNOWN_ORIGINS.union(options.origin))
    serve(service, listener, options.host)


def _create_parser() -> ArgumentParser:
    parser = ArgumentParser(prog="deterministic-parser-api", description="Serves the parser over HTTP.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    commands.add_parser("openapi", help="print the OpenAPI description, without starting the service")
    command = commands.add_parser("serve", help="start the service")
    command.add_argument("--host", default="127.0.0.1", help="the address to listen on; default: %(default)s")
    command.add_argument(
        "--port",
        type=_read_port,
        default=4281,
        metavar="N",
        help="default: %(default)s; with 0 the system chooses a free one",
    )
    command.add_argument(
        "--origin",
        type=_read_origin,
        action="append",
        default=[],
        metavar="ADDRESS",
        help="also answer the web page at this address; can be repeated",
    )
    for name, default in DEFAULT_MAXIMUM.model_dump().items():
        description = f"the most that a request can ask for; default: {default}"
        option = name.replace("_", "-")
        command.add_argument(f"--{option}", type=_read_amount, default=default, metavar="N", help=description)
    return parser


def _read_port(text: str) -> int:
    port = int(text)
    if not 0 <= port <= HIGHEST_PORT:
        message = f"must be from 0 to {HIGHEST_PORT}"
        raise ArgumentTypeError(message)
    return port


def _read_amount(text: str) -> int:
    amount = int(text)
    if amount < 1:
        message = "must be at least 1"
        raise ArgumentTypeError(message)
    return amount


def _read_origin(text: str) -> str:
    """Takes the part of a web address that a browser sends as the origin."""
    message = f"not the address of a web page, such as https://example.com: {text}"
    try:
        url = Url(text)
    except ValueError:
        raise ArgumentTypeError(message) from None
    if url.scheme not in {"http", "https"}:
        raise ArgumentTypeError(message)
    origin = f"{url.scheme}://{url.host}"
    return origin if (url.scheme, url.port) in DEFAULT_PORTS else f"{origin}:{url.port}"


def _read_maximum(options: Namespace) -> RequestedLimits:
    maximum = RequestedLimits(**{name: getattr(options, name) for name in RequestedLimits.model_fields})
    # Finds what the parser cannot work with now and not at the first request.
    maximum.to_limits()
    return maximum
