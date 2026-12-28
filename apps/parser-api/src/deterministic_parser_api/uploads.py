"""Takes uploaded PDFs and parses a few of them at a time. They stay in memory, and only as long as needed."""

import asyncio
from functools import partial
from typing import TYPE_CHECKING

from anyio import CapacityLimiter
from anyio.to_thread import run_sync
from deterministic_parser import ParseStoppedError, ParseStopper, parse_pdf
from fastapi import HTTPException, status
from starlette.requests import ClientDisconnect

if TYPE_CHECKING:
    from deterministic_parser import Limits, ParseResult
    from fastapi import Request

MEGABYTE = 1024 * 1024
LONGEST_PAUSE_SECONDS = 30
# One more second is allowed for each megabyte of the limit.
UPLOAD_SECONDS = 60


class UploadTooLargeError(Exception):
    """The PDF is larger than the limit."""


class ParsingQueue:
    """Lets every file wait until a processor core is free for it.

    As many files again as are being parsed may already be in memory, so that a slow upload does not keep a core idle.
    All others are not read yet: the network holds them back, so they take almost no memory here.
    """

    def __init__(self, cores: int) -> None:
        """Creates an empty queue."""
        self._in_memory = CapacityLimiter(2 * cores)
        self._in_work = CapacityLimiter(cores)

    async def parse(self, request: Request, limits: Limits) -> ParseResult:
        """Reads the PDF of a request and parses it, each when its turn comes."""
        if int(request.headers.get("content-length", 0)) > limits.max_bytes:
            raise UploadTooLargeError
        async with self._in_memory:
            pdf = await _receive(request, limits.max_bytes)
            async with self._in_work:
                return await _parse_for_client(request, pdf, limits)


async def _parse_for_client(request: Request, pdf: bytes, limits: Limits) -> ParseResult:
    """Parses until there is a result, the client leaves or the service stops."""
    stopper = ParseStopper()
    parse = partial(parse_pdf, pdf, limits=limits, stopper=stopper)
    watch = asyncio.create_task(_stop_without_client(request, stopper))
    try:
        # The queue is the limit, so the thread needs none that others share.
        return await run_sync(parse, limiter=CapacityLimiter(1))
    except ParseStoppedError:
        raise _create_break_off_error() from None
    finally:
        watch.cancel()
        stopper.stop()


async def _stop_without_client(request: Request, stopper: ParseStopper) -> None:
    message = await request.receive()
    while message["type"] != "http.disconnect":
        message = await request.receive()
    stopper.stop()


async def _receive(request: Request, max_bytes: int) -> bytes:
    try:
        return await _read_body(request, max_bytes)
    except ClientDisconnect:
        raise _create_break_off_error() from None
    except TimeoutError:
        raise HTTPException(status.HTTP_408_REQUEST_TIMEOUT, "The PDF did not arrive in time") from None


async def _read_body(request: Request, max_bytes: int) -> bytes:
    """Reads the body, or only as much of it as shows that it is too large."""
    clock = asyncio.get_running_loop()
    parts = []
    size = 0
    longest = UPLOAD_SECONDS + max_bytes / MEGABYTE
    async with asyncio.timeout(longest), asyncio.timeout(LONGEST_PAUSE_SECONDS) as pause:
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
