"""Runs the service on an address of this machine."""

import socket
import sys
from contextlib import suppress
from ipaddress import ip_address
from typing import TYPE_CHECKING

from uvicorn import Config, Server

if TYPE_CHECKING:
    from starlette.types import ASGIApp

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
    config = Config(
        service,
        http="h11",
        ws="none",
        lifespan="off",
        # It would hold whatever a client writes into the address.
        access_log=False,
        log_level="warning",
        proxy_headers=False,
        server_header=False,
        # Files that wait would otherwise still be read. One that is being read cannot be stopped from here.
        timeout_graceful_shutdown=0,
    )
    with suppress(KeyboardInterrupt):
        _AnnouncingServer(config, host).run(sockets=[listener])


class _AnnouncingServer(Server):
    """Says where it runs as soon as it can also be stopped, because a script may do that at once."""

    def __init__(self, config: Config, host: str) -> None:
        super().__init__(config)
        self._host = host

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        for listener in sockets or ():
            _announce(listener, self._host)


def _announce(listener: socket.socket, host: str) -> None:
    address, port, *_ = listener.getsockname()
    own_address = f"http://{_name_host(host)}:{port}"
    sys.stdout.write(f"The parser service runs at {own_address} until you press Ctrl+C\n")
    sys.stdout.flush()
    if not ip_address(address).is_loopback:
        sys.stderr.write(WARNING)


def _name_host(host: str) -> str:
    """Writes the host as a part of a web address; the name of this machine also works for "all addresses"."""
    if host in {"127.0.0.1", "0.0.0.0", "::"}:  # noqa: S104 -- it only compares
        return "localhost"
    return f"[{host}]" if ":" in host else host
