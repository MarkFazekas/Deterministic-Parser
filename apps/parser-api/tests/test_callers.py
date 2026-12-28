"""Tests of the service: whom it answers."""

import socket
from pathlib import Path

import pytest
from made_pdfs import HELLO, make_pdf
from running import Answer, Service, run_service

HELLO_PDF = make_pdf(HELLO)
PUBLISHED_PAGE = "https://markfazekas.github.io"
ALLOW_ORIGIN = "access-control-allow-origin"


def ask_before_upload(service: Service, origin: str) -> Answer:
    """Asks what a browser asks before it sends a PDF to a private address of another origin."""
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
        "Access-Control-Request-Private-Network": "true",
    }
    return service.request("OPTIONS", "/parse", headers=headers)


def parse_for_page(service: Service, origin: str, query: str = "") -> Answer:
    return service.parse(HELLO_PDF, query, {"Origin": origin})


@pytest.mark.parametrize("origin", [PUBLISHED_PAGE, "http://localhost:4200"])
def test_known_page_may_send_a_pdf(service: Service, origin: str) -> None:
    permission = ask_before_upload(service, origin)

    assert permission.status == 200
    assert permission.headers[ALLOW_ORIGIN] == origin
    assert "POST" in permission.headers["access-control-allow-methods"]
    assert "Content-Type" in permission.headers["access-control-allow-headers"]
    assert permission.headers["access-control-allow-private-network"] == "true"


@pytest.mark.parametrize("origin", [PUBLISHED_PAGE, "http://localhost:4200"])
def test_known_page_can_read_the_answer(service: Service, origin: str) -> None:
    answer = parse_for_page(service, origin)
    refusal = parse_for_page(service, origin, "?max_pages=0")

    assert answer.outcome == "unknown_layout"
    assert answer.headers[ALLOW_ORIGIN] == origin
    refusal.assert_refused(422)
    assert refusal.headers[ALLOW_ORIGIN] == origin


@pytest.mark.parametrize(
    "origin", ["https://example.com", "null", "http://localhost:4201", f"{PUBLISHED_PAGE}.example"]
)
def test_other_page_is_refused(service: Service, origin: str) -> None:
    answers = (
        ask_before_upload(service, origin),
        parse_for_page(service, origin),
        service.get("/", {"Origin": origin}),
    )
    for answer in answers:
        answer.assert_refused(403)
        assert ALLOW_ORIGIN not in answer.headers


def test_added_page_is_answered_beside_the_known_ones() -> None:
    # The user copies the address of the page; a browser sends only its origin.
    options = ("--origin", "https://Example.com:443/parser/?a=b", "--origin", "http://[::1]:8080")
    with run_service(*options) as service:
        for origin in ("https://example.com", "http://[::1]:8080", PUBLISHED_PAGE):
            answer = parse_for_page(service, origin)
            assert answer.headers[ALLOW_ORIGIN] == origin
        parse_for_page(service, "https://example.org").assert_refused(403)


@pytest.mark.parametrize("host", ["localhost", "LOCALHOST:4281", "127.0.0.1:4281", "[::1]:4281", "192.0.2.7"])
def test_own_host_is_answered(service: Service, host: str) -> None:
    assert service.get("/", {"Host": host}).status == 200


@pytest.mark.parametrize(
    "host", ["example.com", "example.com:4281", "localhost.example.com", "127.0.0.1.example.com", "", "[::1"]
)
def test_foreign_host_is_refused(service: Service, host: str) -> None:
    for path in ("/", "/openapi.json", "/missing"):
        assert service.get(path, {"Host": host}).status == 403


def test_listens_on_loopback_unless_told_otherwise(service: Service) -> None:
    # The whole of 127.0.0.0/8 is this machine, so the second address stands for any other than the default.
    assert is_reachable("127.0.0.1", service.port)
    assert not is_reachable("127.0.0.2", service.port)


def test_other_address_is_possible_with_a_warning() -> None:
    with run_service("--host", "0.0.0.0") as service:  # noqa: S104 -- the option exists for this
        assert is_reachable("127.0.0.2", service.port)
        assert service.greeting.startswith("The parser service runs at http://localhost:")
    assert "other machines can reach this service" in "".join(service.log)


def test_name_given_as_host_is_answered(service: Service) -> None:
    # A short form of 127.0.0.1 that only the system understands, like the name of a machine.
    header = {"Host": "127.1"}
    assert service.get("/", header).status == 403

    with run_service("--host", "127.1") as named:
        assert named.get("/", header).status == 200
        assert named.get("/", {"Host": "example.com"}).status == 403
    assert named.log == ["", ""]


@pytest.mark.skipif(not Path("/proc/net/if_inet6").exists(), reason="the machine has no IPv6")
def test_ipv6_works() -> None:
    with run_service("--host", "::1") as service:
        assert is_reachable("::1", service.port)
        assert not is_reachable("127.0.0.1", service.port)


def is_reachable(address: str, port: int) -> bool:
    try:
        connection = socket.create_connection((address, port), timeout=5)
    except ConnectionRefusedError:
        return False
    connection.close()
    return True
