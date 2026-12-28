"""The command that starts the service."""

import socket
from argparse import ArgumentParser
from contextlib import suppress

from uvicorn import Config, Server

from deterministic_parser_api.service import create_service


def main() -> None:
    """Runs the command."""
    parser = ArgumentParser(prog="deterministic-parser-api", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")
    command = commands.add_parser("serve", help="start the service")
    command.add_argument("--port", type=int, default=4281)
    options = parser.parse_args()
    listener = socket.create_server(("127.0.0.1", options.port))
    server = Server(Config(create_service(), log_level="warning"))
    with suppress(KeyboardInterrupt):
        print(f"The parser service runs at http://localhost:{listener.getsockname()[1]}", flush=True)
        server.run(sockets=[listener])
