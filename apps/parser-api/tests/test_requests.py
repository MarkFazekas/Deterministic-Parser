"""Tests of the service: which requests it refuses, and the limits that a request can ask for."""

from itertools import repeat

import pytest
from made_pdfs import HELLO, fill_up, make_pdf
from running import Answer, Service, announce, read_answer, run_service

MEGABYTE = 1024 * 1024
HELLO_PDF = make_pdf(HELLO)
LONG_PDF = make_pdf(*repeat(HELLO, 251))


@pytest.mark.parametrize("content_type", ["text/plain", "multipart/form-data; boundary=x", "application/json", ""])
def test_only_a_pdf_is_accepted(service: Service, content_type: str) -> None:
    answer = service.parse(HELLO_PDF, headers={"Content-Type": content_type})

    answer.assert_refused(415)


def test_type_may_have_parameters(service: Service) -> None:
    assert service.parse(HELLO_PDF, headers={"Content-Type": "Application/PDF; version=1.7"}).status == 200


def test_announced_size_is_refused_before_the_content(service: Service) -> None:
    with service.start_upload(announce(10 * MEGABYTE + 1)) as connection:
        assert_too_large(read_answer(connection))


def test_too_large_content_is_refused_before_its_end(service: Service) -> None:
    chunks = b"%x\r\n%b\r\n" % (MEGABYTE, bytes(MEGABYTE)) * 11
    with service.start_upload({"Transfer-Encoding": "chunked"}, chunks) as connection:
        assert_too_large(read_answer(connection))


def test_refusal_reaches_a_client_that_sends_it_all(service: Service) -> None:
    assert_too_large(service.parse(HELLO_PDF.ljust(30 * MEGABYTE)))


def test_largest_file_is_accepted(service: Service) -> None:
    assert service.parse(fill_up(HELLO_PDF, 10 * MEGABYTE)).outcome == "unknown_layout"


def test_request_can_ask_for_less(service: Service) -> None:
    assert_too_large(service.parse(HELLO_PDF.ljust(2 * MEGABYTE), "?max_megabytes=1"))
    assert service.parse(make_pdf(HELLO, HELLO), "?max_pages=1").outcome == "too_many_pages"


@pytest.mark.parametrize(
    "query",
    ["max_megabytes=11", "max_pages=251", "max_seconds=61", "max_memory_megabytes=1025", f"max_pages={10**30}"],
)
def test_default_limits_are_the_maximum(service: Service, query: str) -> None:
    answer = service.parse(HELLO_PDF, f"?{query}")

    assert answer.status == 422
    name, _, _ = query.partition("=")
    assert str(answer.document["detail"]).startswith(f"{name} must be at most")


@pytest.mark.parametrize("query", ["max_pages=0", "max_seconds=-1", "max_megabytes=x", "max_page=3"])
def test_wrong_limit_is_refused_without_repeating_it(service: Service, query: str) -> None:
    answer = service.parse(HELLO_PDF, f"?{query}")

    name, _, amount = query.partition("=")
    answer.assert_refused(422)
    assert str(answer.document["detail"]).startswith(name)
    assert f"'{amount}'" not in answer.text


def test_higher_maximum_is_only_for_requests_that_ask() -> None:
    options = "--max-megabytes 12 --max-pages 251 --max-seconds 90 --max-memory-megabytes 2000"
    query = "?max_megabytes=12&max_pages=251&max_seconds=90&max_memory_megabytes=2000"
    large_pdf = fill_up(LONG_PDF, 11 * MEGABYTE)

    with run_service(*options.split()) as service:
        assert service.parse(large_pdf, query).outcome == "unknown_layout"
        assert service.parse(LONG_PDF).outcome == "too_many_pages"
        assert_too_large(service.parse(large_pdf))
        assert service.parse(HELLO_PDF, "?max_pages=252").status == 422


def test_lower_maximum_holds_for_every_request() -> None:
    with run_service("--max-pages", "1") as service:
        assert service.parse(make_pdf(HELLO, HELLO)).outcome == "too_many_pages"
        assert service.parse(HELLO_PDF, "?max_pages=2").status == 422


def test_nothing_else_is_there(service: Service) -> None:
    service.get("/missing").assert_refused(404)
    service.get("/parse").assert_refused(405)


def test_refusal_reaches_a_client_that_asks_first(service: Service) -> None:
    with service.start_upload({**announce(2**40), "Expect": "100-continue"}) as connection:
        assert_too_large(read_answer(connection))


def assert_too_large(answer: Answer) -> None:
    """Expects the envelope that the command line prints, under the status of a wrong request."""
    assert answer.status == 413
    assert answer.document["status"] == "unreadable_file"
    assert answer.outcome == "too_large"
