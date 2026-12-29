"""Starts the real command and talks to it over HTTP."""

import json
import os
import re
import signal
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.client import HTTPConnection
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping

COMMAND = str(Path(sys.executable).with_name("deterministic-parser-api"))
type Headers = Mapping[str, str]

NO_HEADERS: Headers = MappingProxyType({})
PDF_TYPE: Headers = MappingProxyType({"Content-Type": "application/pdf"})
# Longer than any service needs to end.
STOP_SECONDS = 60
ASK_FIRST: Headers = MappingProxyType({"Expect": "100-continue"})


@dataclass(frozen=True)
class Answer:
    """What the service answered."""

    status: int
    headers: Mapping[str, str]
    text: str

    @property
    def document(self) -> dict[str, object]:
        """The body as JSON."""
        document: dict[str, object] = json.loads(self.text)
        return document

    @property
    def outcome(self) -> object:
        """The status of the result, or the reason why the PDF cannot be read."""
        return self.document.get("reason", self.document["status"])

    def assert_refused(self, status: int) -> None:
        """Expects a refusal, which says why and nothing else."""
        assert self.status == status
        assert list(self.document) == ["detail"]


@dataclass
class Service:
    """A running service."""

    process: subprocess.Popen[str]
    greeting: str
    # What it wrote until it stopped, on both outputs.
    log: list[str] = field(default_factory=list)

    @property
    def port(self) -> int:
        """The port that the system chose."""
        found = re.search(r"http://\S+:(\d+)", self.greeting)
        assert found, self.greeting
        return int(found[1])

    @contextmanager
    def connect(self) -> Iterator[HTTPConnection]:
        """Opens a connection."""
        connection = HTTPConnection("127.0.0.1", self.port, timeout=60)
        try:
            yield connection
        finally:
            connection.close()

    @contextmanager
    def start_upload(self, headers: Headers, start: bytes = b"", query: str = "") -> Iterator[HTTPConnection]:
        """Sends the headers and the start of the body as they are, whether or not that is a whole request."""
        with self.connect() as connection:
            connection.putrequest("POST", f"/parse{query}")
            for name, text in {**PDF_TYPE, **headers}.items():
                connection.putheader(name, text)
            connection.endheaders()
            connection.send(start)
            yield connection

    @contextmanager
    def enter_queue(self, pdf: bytes, query: str = "") -> Iterator[HTTPConnection]:
        """Runs the block when the service has taken a file into its queue and waits for the content."""
        headers = {**announce(len(pdf)), **ASK_FIRST}
        with self.start_upload(headers, query=query) as connection:
            assert connection.sock is not None
            # The service asks for the content only then.
            request = connection.sock.recv(1024)
            assert request.startswith(b"HTTP/1.1 100 "), request
            yield connection

    def get(self, path: str, headers: Headers = NO_HEADERS) -> Answer:
        """Asks for something."""
        return self.request("GET", path, headers=headers)

    def request(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        headers: Headers = NO_HEADERS,
    ) -> Answer:
        """Sends one request and reads the answer."""
        with self.connect() as connection:
            connection.request(method, path, body, dict(headers))
            return read_answer(connection)

    def parse(self, pdf: bytes, query: str = "", headers: Headers = NO_HEADERS) -> Answer:
        """Sends a PDF."""
        return self.request("POST", f"/parse{query}", pdf, {**PDF_TYPE, **headers})


def announce(size: int) -> dict[str, str]:
    """Makes the header that says how large the body will be."""
    return {"Content-Length": str(size)}


def read_answer(connection: HTTPConnection) -> Answer:
    """Reads the answer to a request that was sent."""
    response = connection.getresponse()
    text = response.read().decode()
    return Answer(response.status, dict(response.headers), text)


@contextmanager
def run_service(
    *options: str,
    command: tuple[str, ...] = (COMMAND,),
    env: Mapping[str, str] | None = None,
    stop_signal: signal.Signals = signal.SIGINT,
    exit_code: int = 0,
) -> Iterator[Service]:
    """Starts a service on a free port and stops it, unless told otherwise like Ctrl+C does."""
    process = subprocess.Popen(  # noqa: S603 -- the command and its arguments come from the tests
        [*command, "serve", "--port", "0", *options],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        env=env,
        # A group of its own, so that the processes in which it reads the files can be ended with it.
        start_new_session=True,
    )
    with process:
        assert process.stdout is not None
        service = Service(process, process.stdout.readline())
        try:
            yield service
        finally:
            process.send_signal(stop_signal)
            service.log += _wait_for_the_end(process)
    assert process.returncode == exit_code, service.log


def _wait_for_the_end(process: subprocess.Popen[str]) -> tuple[str, str]:
    try:
        return process.communicate(timeout=STOP_SECONDS)
    except subprocess.TimeoutExpired:
        # Otherwise the tests would wait for it forever, and the files that hang would go on without it.
        _kill_group(process)
        raise


def _kill_group(process: subprocess.Popen[str]) -> None:
    if sys.platform == "win32":
        process.kill()
    else:
        os.killpg(process.pid, signal.SIGKILL)
