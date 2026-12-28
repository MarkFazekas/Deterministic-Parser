"""The HTTP endpoints, a thin adapter over the parse operation."""

import os
from asyncio import CancelledError
from importlib.metadata import version
from types import MappingProxyType
from typing import TYPE_CHECKING, Annotated, Any, Literal

from deterministic_parser import ParseResult, UnreadableFile, UnreadableReason, serialize_result
from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from deterministic_parser_api.limits import RequestedLimits
from deterministic_parser_api.uploads import ParsingQueue, UploadTooLargeError

if TYPE_CHECKING:
    from collections.abc import Mapping

PDF_TYPE = "application/pdf"
UNACCEPTABLE = status.HTTP_422_UNPROCESSABLE_CONTENT
REFUSALS: Mapping[int, str] = MappingProxyType(
    {
        status.HTTP_400_BAD_REQUEST: "The request is malformed, or the PDF did not arrive completely",
        status.HTTP_403_FORBIDDEN: "The web page or the name of the host is not allowed",
        status.HTTP_408_REQUEST_TIMEOUT: "The PDF did not arrive in time",
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: "The body is not sent as a PDF",
        UNACCEPTABLE: "A limit is wrong or over the maximum of the service",
        status.HTTP_500_INTERNAL_SERVER_ERROR: "The service failed",
        status.HTTP_503_SERVICE_UNAVAILABLE: "The service is stopping",
    },
)

router = APIRouter()


class ServiceStatus(BaseModel):
    """Says that the service is running."""

    service: Literal["deterministic-parser"]


class Refusal(BaseModel):
    """Why the service does not do what the request asks for."""

    detail: str = Field(description="For reading; the wording may change")


def is_pdf_type(content_type: str) -> bool:
    """Compares the type without its parameters."""
    name, _, _ = content_type.partition(";")
    return name.strip().lower() == PDF_TYPE


def describe_early_refusals() -> dict[int | str, dict[str, Any]]:
    """Describes what a request gets before it reaches any endpoint."""
    forbidden = status.HTTP_403_FORBIDDEN
    return {
        # The server itself answers a request that is not proper HTTP, and it does not write JSON.
        status.HTTP_400_BAD_REQUEST: {
            "description": "The request is malformed",
            "content": {"text/plain": {"schema": {"type": "string"}}},
        },
        forbidden: {"model": Refusal, "description": REFUSALS[forbidden]},
    }


def describe_answers() -> dict[int | str, dict[str, Any]]:
    """Describes every answer of the parse endpoint other than a result."""
    answers = describe_early_refusals()
    for code, reason in REFUSALS.items():
        answers.setdefault(code, {}).update(model=Refusal, description=reason)
    too_large = "The PDF is larger than the limit; the reason is `too_large`"
    answers[status.HTTP_413_CONTENT_TOO_LARGE] = {"model": UnreadableFile, "description": too_large}
    return answers


def describe_upload() -> dict[str, Any]:
    """Describes the body: the bytes of the PDF and nothing else.

    A form would also carry the name of the file, and the framework would write a large one to the disk.
    """
    binary = {"type": "string", "format": "binary"}
    return {"requestBody": {"required": True, "content": {PDF_TYPE: {"schema": binary}}}}


@router.get("/", operation_id="getStatus", responses=describe_early_refusals())
async def get_status() -> ServiceStatus:
    """Says that the service is running."""
    return ServiceStatus(service="deterministic-parser")


@router.post(
    "/parse",
    operation_id="parse",
    response_model=ParseResult,
    response_description="The result, with any status",
    responses=describe_answers(),
    openapi_extra=describe_upload(),
)
async def parse(request: Request, requested: Annotated[RequestedLimits, Query()]) -> Response:
    """Reads the PDF in the body and returns the result, the same as that of the command line.

    Every status is an ordinary answer, also that of a PDF that cannot be read. The request waits while the service is
    busy with other files.
    """
    limits = requested.fit_into(request.app.state.maximum)
    # Also makes the browser ask first, because a form of a web page cannot send this type.
    if not is_pdf_type(request.headers.get("content-type", "")):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, f"Only {PDF_TYPE} is accepted")
    queue: ParsingQueue = request.app.state.queue
    try:
        answer = await queue.parse(request, limits)
    except CancelledError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The service is stopping") from None
    return _write_result(answer)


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
    )
    service.state.maximum = maximum
    service.state.queue = ParsingQueue(os.process_cpu_count() or 1)
    service.include_router(router)
    service.exception_handler(RequestValidationError)(_refuse_parameters)
    service.exception_handler(UploadTooLargeError)(_refuse_size)
    service.exception_handler(Exception)(_report_failure)
    return service


def _write_result(answer: ParseResult, status_code: int = status.HTTP_200_OK) -> Response:
    # The result has its own way of writing JSON, which the command line uses too.
    return Response(serialize_result(answer), status_code, {"Cache-Control": "no-store"}, "application/json")


def _refuse_parameters(_request: Request, error: RequestValidationError) -> Response:
    # The answer of FastAPI itself would repeat what was sent.
    problems = []
    for problem in error.errors():
        name = problem["loc"][-1]
        problems.append(f"{name}: {problem['msg']}")
    return JSONResponse({"detail": "; ".join(problems)}, UNACCEPTABLE)


def _refuse_size(_request: Request, _error: UploadTooLargeError) -> Response:
    return _write_result(UnreadableFile(reason=UnreadableReason.TOO_LARGE), status.HTTP_413_CONTENT_TOO_LARGE)


def _report_failure(_request: Request, _error: Exception) -> Response:
    detail = "The service failed. The window in which it runs says where"
    return JSONResponse({"detail": detail}, status.HTTP_500_INTERNAL_SERVER_ERROR)
