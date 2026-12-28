"""The HTTP endpoints, a thin adapter over the parse operation."""

import os
from functools import partial
from importlib.metadata import version
from typing import Annotated, Any, Literal

from deterministic_parser import ParseResult, UnreadableFile, UnreadableReason, parse_pdf, serialize_result
from fastapi import FastAPI, HTTPException, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from deterministic_parser_api.limits import LimitExceededError, RequestedLimits
from deterministic_parser_api.uploads import ParsingQueue, UploadTooLargeError

PDF_TYPE = "application/pdf"


# A browser sends a file like this with `fetch`. A form would add its name, and the framework would write it to disk.
PDF_BODY = {"required": True, "content": {PDF_TYPE: {"schema": {"type": "string", "format": "binary"}}}}


class ServiceStatus(BaseModel):
    """Says that the service is running."""

    service: Literal["deterministic-parser"]


class Refusal(BaseModel):
    """Why the service does not do what the request asks for."""

    detail: str = Field(description="For reading; the wording may change")


REFUSALS: dict[int | str, dict[str, Any]] = {
    400: {"model": Refusal, "description": "The PDF did not arrive completely"},
    403: {"model": Refusal, "description": "The web page or the name of the host is not allowed"},
    408: {"model": Refusal, "description": "The PDF stopped arriving"},
    413: {"model": UnreadableFile, "description": "The PDF is larger than the limit; the reason is `too_large`"},
    415: {"model": Refusal, "description": "The body is not sent as a PDF"},
    422: {"model": Refusal, "description": "A limit is wrong or over the maximum of the service"},
    500: {"model": Refusal, "description": "The service failed"},
}


class Endpoints:
    """What the service answers."""

    def __init__(self, maximum: RequestedLimits) -> None:
        """Sets what a request can ask for."""
        self._maximum = maximum
        self._queue = ParsingQueue(os.process_cpu_count() or 1)

    async def get_status(self) -> ServiceStatus:
        """Says that the service is running."""
        return ServiceStatus(service="deterministic-parser")

    async def parse(self, request: Request, requested: Annotated[RequestedLimits, Query()]) -> Response:
        """Reads the PDF in the body and returns the result, the same as that of the command line.

        Every status is an ordinary answer, also a PDF that cannot be read. While other files are being read, the
        request waits.
        """
        limits = requested.fit_into(self._maximum)
        content_type = request.headers.get("content-type", "").partition(";")[0]
        # Also makes the browser ask first, because a form of a web page cannot send this type.
        if content_type.strip().lower() != PDF_TYPE:
            raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Only {PDF_TYPE} is accepted")
        return _write_result(await self._queue.parse(request, limits.max_bytes, partial(parse_pdf, limits=limits)))


def create_service(maximum: RequestedLimits) -> FastAPI:
    """Creates the service without starting it; `maximum` is what a request can ask for."""
    service = FastAPI(
        title="Deterministic Parser",
        version=version("deterministic-parser-api"),
        description="Turns a born-digital PDF into structured data. It neither stores nor logs anything of a PDF.",
        # Its pages would load code from a public server.
        docs_url=None,
        redoc_url=None,
        # An environment variable could otherwise make it send errors and addresses to another machine.
        telemetry={"tracing": False, "metrics": False, "logs": False},
        exception_handlers={
            RequestValidationError: _refuse_parameters,
            LimitExceededError: _refuse_limit,
            UploadTooLargeError: _refuse_size,
            Exception: _report_failure,
        },
    )
    endpoints = Endpoints(maximum)
    service.add_api_route("/", endpoints.get_status, operation_id="getStatus")
    service.add_api_route(
        "/parse",
        endpoints.parse,
        methods=["POST"],
        operation_id="parse",
        response_model=ParseResult,
        response_description="The result, with any status",
        responses=REFUSALS,
        openapi_extra={"requestBody": PDF_BODY},
    )
    return service


def _write_result(answer: ParseResult, status_code: int = status.HTTP_200_OK) -> Response:
    # The result has its own way of writing JSON, which the command line uses too.
    return Response(serialize_result(answer), status_code, {"Cache-Control": "no-store"}, "application/json")


def _refuse_parameters(_: Request, error: RequestValidationError) -> Response:
    # The answer of FastAPI itself would repeat what was sent.
    problems = [f"{problem['loc'][-1]}: {problem['msg']}" for problem in error.errors()]
    return JSONResponse({"detail": "; ".join(problems)}, status.HTTP_422_UNPROCESSABLE_CONTENT)


def _refuse_limit(_: Request, error: LimitExceededError) -> Response:
    return JSONResponse({"detail": str(error)}, status.HTTP_422_UNPROCESSABLE_CONTENT)


def _refuse_size(_: Request, __: UploadTooLargeError) -> Response:
    return _write_result(UnreadableFile(reason=UnreadableReason.TOO_LARGE), status.HTTP_413_CONTENT_TOO_LARGE)


def _report_failure(_: Request, __: Exception) -> Response:
    detail = "The service failed. The window in which it runs says where"
    return JSONResponse({"detail": detail}, status.HTTP_500_INTERNAL_SERVER_ERROR)
