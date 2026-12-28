"""Takes uploaded PDFs and parses a few of them at a time. They stay in memory, and only as long as needed."""

import asyncio
from typing import TYPE_CHECKING

from anyio import CapacityLimiter
from anyio.to_thread import run_sync
from fastapi import HTTPException, status
from starlette.requests import ClientDisconnect

if TYPE_CHECKING:
    from collections.abc import Callable

    from deterministic_parser import ParseResult
    from fastapi import Request

LONGEST_PAUSE_SECONDS = 30


class UploadTooLargeError(Exception):
    """The PDF is larger than the limit."""


class ParsingQueue:
    """Lets every file wait until a processor core is free for it.

    As many files again as are being parsed may already be in memory, so that a slow upload does not keep a core idle.
    All others are not read yet: the network holds them back at the client, where they cost this machine nothing.
    """

    def __init__(self, cores: int) -> None:
        """Creates an empty queue."""
        self._in_memory = CapacityLimiter(2 * cores)
        self._in_work = CapacityLimiter(cores)

    async def parse(self, request: Request, max_bytes: int, parse: Callable[[bytes], ParseResult]) -> ParseResult:
        """Reads the PDF of a request and parses it, each when its turn comes."""
        if int(request.headers.get("content-length", 0)) > max_bytes:
            raise UploadTooLargeError
        async with self._in_memory:
            pdf = await _receive(request, max_bytes)
            async with self._in_work:
                if await request.is_disconnected():
                    raise _create_break_off_error()
                # The queue is the limit, so the thread needs none that others share. A started parse cannot be
                # stopped from here; it keeps its place until it ends, at its time limit at the latest.
                return await run_sync(parse, pdf, limiter=CapacityLimiter(1))


async def _receive(request: Request, max_bytes: int) -> bytes:
    try:
        return await _read_body(request, max_bytes)
    except ClientDisconnect:
        raise _create_break_off_error() from None
    except TimeoutError:
        raise HTTPException(status.HTTP_408_REQUEST_TIMEOUT, "The PDF stopped arriving") from None


async def _read_body(request: Request, max_bytes: int) -> bytes:
    """Reads the body, or only as much of it as shows that it is too large."""
    clock = asyncio.get_running_loop()
    parts = []
    size = 0
    async with asyncio.timeout(LONGEST_PAUSE_SECONDS) as pause:
        async for part in request.stream():
            pause.reschedule(clock.time() + LONGEST_PAUSE_SECONDS)
            size += len(part)
            if size > max_bytes:
                raise UploadTooLargeError
            parts.append(part)
    return b"".join(parts)


def _create_break_off_error() -> HTTPException:
    # Nobody receives this answer.
    return HTTPException(status.HTTP_400_BAD_REQUEST, "The PDF did not arrive completely")
