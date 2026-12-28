"""The HTTP endpoints, a thin adapter over the parse operation."""

from typing import Literal

from anyio.to_thread import run_sync
from deterministic_parser import ParseResult, parse_pdf, serialize_result
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel


class ServiceStatus(BaseModel):
    """Says that the service is running."""

    service: Literal["deterministic-parser"] = "deterministic-parser"


def create_service() -> FastAPI:
    """Creates the service without starting it."""
    service = FastAPI(title="Deterministic Parser")

    @service.get("/")
    async def get_status() -> ServiceStatus:
        return ServiceStatus()

    @service.post("/parse", response_model=ParseResult)
    async def parse(request: Request) -> Response:
        answer = await run_sync(parse_pdf, await request.body())
        return Response(serialize_result(answer), media_type="application/json")

    return service
