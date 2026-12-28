"""Runs the service on an address of this machine."""

import asyncio
import signal
import socket
import sys
from contextlib import suppress
from ipaddress import ip_address
from typing import TYPE_CHECKING

from deterministic_parser.core_dumps import forbid_core_dumps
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
        # Files that wait would otherwise still be read.
        timeout_graceful_shutdown=0,
    )
    # Ctrl+\ and a crash would otherwise store the PDFs that the service holds.
    forbid_core_dumps()
    with suppress(KeyboardInterrupt):
        _AnnouncingServer(config, host).run(sockets=[listener])


class _AnnouncingServer(Server):
    """Says where it runs as soon as it can also be stopped, because a script may do that at once."""

    def __init__(self, config: Config, host: str) -> None:
        super().__init__(config)
        self._host = host
        # The server itself knows only the other signals. Windows does not have this one, and `nohup` switches it off.
        self._hangup = getattr(signal, "SIGHUP", None)
        if self._hangup and signal.getsignal(self._hangup) != signal.SIG_DFL:
            self._hangup = None

    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        if self._hangup:
            signal.signal(self._hangup, self.handle_exit)
        for listener in sockets or ():
            _announce(listener, self._host)

    async def shutdown(self, sockets: list[socket.socket] | None = None) -> None:
        await super().shutdown(sockets)
        # A signal may end the process right after this, before the cancelled requests have ended their work.
        await asyncio.gather(*self.server_state.tasks, return_exceptions=True)
        if self._hangup:
            signal.signal(self._hangup, signal.SIG_DFL)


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
