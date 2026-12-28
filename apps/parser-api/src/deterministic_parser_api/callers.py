"""Decides whom the service answers.

Any web page that the user visits can send requests to this machine, so only allowed pages get an answer. A program
other than a browser sends no origin and needs no permission.
"""

import logging
import re
from ipaddress import ip_address
from traceback import format_tb
from typing import TYPE_CHECKING

from fastapi import status
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.middleware.cors import CORSMiddleware

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet

    from starlette.types import ASGIApp, Receive, Scope, Send

# The published page and the one that `npm start` serves.
KNOWN_ORIGINS = frozenset(("https://markfazekas.github.io", "http://localhost:4200"))

logger = logging.getLogger(__name__)


class CallerCheck:
    """Refuses foreign callers before anything else sees the request."""

    def __init__(self, service: ASGIApp, own_name: str, origins: AbstractSet[str]) -> None:
        """Puts the check around a service."""
        self._own_name = own_name.lower()
        self._origins = origins
        # Tells the browser that a page may read the answers, also from a public page to a private address.
        self._service = CORSMiddleware(
            service,
            allow_origins=origins,
            allow_methods=("GET", "POST"),
            allow_private_network=True,
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Answers one request."""
        if not self._is_allowed(Headers(scope=scope)):
            detail = "This service answers only the web pages that it was started for, and only under its own address"
            await JSONResponse({"detail": detail}, status.HTTP_403_FORBIDDEN)(scope, receive, send)
            return
        try:
            await self._service(scope, receive, send)
        except Exception as error:  # noqa: BLE001 -- the caller has its answer, and the server would log the message
            _log_without_message(error)

    def _is_allowed(self, headers: Headers) -> bool:
        origin = headers.get("origin")
        is_known = origin is None or origin in self._origins
        return is_known and self._is_own_host(headers.get("host", ""))

    def _is_own_host(self, header: str) -> bool:
        """Recognises a page that points its own name at this machine (DNS rebinding).

        The browser still sends that name, while an address in numbers cannot be such a trick.
        """
        name = re.sub(r":\d+$", "", header.lower())
        return name in {"localhost", self._own_name} or _is_address(name)


def _is_address(name: str) -> bool:
    try:
        ip_address(name.strip("[]"))
    except ValueError:
        return False
    return True


def _log_without_message(error: Exception) -> None:
    # The message may hold a part of the PDF. The places in the code do not.
    places = "".join(format_tb(error.__traceback__))
    logger.error("The service failed with %s:\n%s", type(error).__name__, places)
