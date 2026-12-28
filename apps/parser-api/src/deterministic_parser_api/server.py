"""Runs the service on an address of this machine."""

import socket
import sys
from contextlib import suppress
from ipaddress import ip_address
from typing import TYPE_CHECKING

from uvicorn import Config, Server

if TYPE_CHECKING:
    from starlette.types import ASGIApp

# After Ctrl+C, uploads and waiting files are given up. A file that is being read still ends first.
STOP_SECONDS = 5
WARNING = (
    "Warning: other machines can reach this service. It has no password, and documents travel to it unencrypted. "
    "Use it only in a network that you trust.\n"
)


def listen(host: str, port: int) -> socket.socket:
    """Reserves the address; from then on, requests wait until the service answers them."""
    # The first address of a name decides between IPv4 and IPv6.
    addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    family = addresses[0][0]
    return socket.create_server((host, port), family=family)


def serve(service: ASGIApp, listener: socket.socket, host: str) -> None:
    """Runs the service until the user stops it."""
    server = Server(
        Config(
            service,
            http="h11",
            ws="none",
            lifespan="off",
            # It would hold whatever a client writes into the address.
            access_log=False,
            log_level="warning",
            proxy_headers=False,
            server_header=False,
            timeout_graceful_shutdown=STOP_SECONDS,
        ),
    )
    address, port, *_ = listener.getsockname()
    with suppress(KeyboardInterrupt):
        own_address = f"http://{_name_host(host)}:{port}"
        sys.stdout.write(f"The parser service runs at {own_address} until you press Ctrl+C\n")
        sys.stdout.flush()
        if not ip_address(address).is_loopback:
            sys.stderr.write(WARNING)
        server.run(sockets=[listener])


def _name_host(host: str) -> str:
    """Writes the host as a part of a web address; the name of this machine also works for "all addresses"."""
    if host in {"127.0.0.1", "0.0.0.0", "::"}:  # noqa: S104 -- it only compares
        return "localhost"
    return f"[{host}]" if ":" in host else host
