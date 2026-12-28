"""Tests of the command: the description of the service, and wrong calls."""

import json
import subprocess
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from running import COMMAND, Service, read_answer

if TYPE_CHECKING:
    from collections.abc import Mapping

STATUSES: Mapping[str, str] = MappingProxyType(
    {
        "complete": "Complete",
        "incomplete": "Incomplete",
        "ambiguous": "Ambiguous",
        "unknown_layout": "UnknownLayout",
        "no_readable_text": "NoReadableText",
        "unreadable_file": "UnreadableFile",
    }
)

ENDPOINTS = (("/", "get"), ("/parse", "post"))
EXPECTED_ANSWERS = ("200", "400", "403", "408", "413", "415", "422", "500", "503")
EXPECTED_DEFAULTS: Mapping[str, int] = MappingProxyType(
    {"max_megabytes": 10, "max_pages": 250, "max_seconds": 60, "max_memory_megabytes": 1024}
)


def run_command(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 -- the command and its arguments come from this file
        [COMMAND, *arguments], capture_output=True, check=False, encoding="utf-8", timeout=60
    )


@pytest.fixture(scope="module")
def description() -> dict[str, Any]:
    """Prints the description without starting the service."""
    process = run_command("openapi")
    assert process.returncode == 0
    printed: dict[str, Any] = json.loads(process.stdout)
    return printed


def test_description_tells_the_statuses_apart(description: dict[str, Any]) -> None:
    answer = get_parse(description)["responses"]["200"]
    schema = answer["content"]["application/json"]["schema"]
    references = {status: f"#/components/schemas/{name}" for status, name in STATUSES.items()}

    assert schema["discriminator"] == {"propertyName": "status", "mapping": references}
    assert schema["oneOf"] == [{"$ref": reference} for reference in references.values()]


@pytest.mark.parametrize("status", STATUSES)
def test_description_of_a_status(description: dict[str, Any], status: str) -> None:
    model = description["components"]["schemas"][STATUSES[status]]

    assert model["properties"]["status"]["const"] == status
    # The JSON always has every field.
    assert set(model["required"]) == set(model["properties"])


def test_description_leaves_the_data_open(description: dict[str, Any]) -> None:
    fields = description["components"]["schemas"]["Complete"]["properties"]

    assert fields["data"] == {"type": "object", "additionalProperties": True}


def test_description_covers_request_and_refusals(description: dict[str, Any]) -> None:
    parse = get_parse(description)
    defaults = {}
    for parameter in parse["parameters"]:
        defaults[parameter["name"]] = parameter["schema"]["default"]

    assert list(parse["requestBody"]["content"]) == ["application/pdf"]
    assert defaults == EXPECTED_DEFAULTS
    assert tuple(sorted(parse["responses"])) == EXPECTED_ANSWERS


def get_parse(description: dict[str, Any]) -> dict[str, Any]:
    endpoint: dict[str, Any] = description["paths"]["/parse"]["post"]
    return endpoint


def test_description_covers_the_status(description: dict[str, Any]) -> None:
    answers = description["paths"]["/"]["get"]["responses"]

    assert tuple(answers) == ("200", "400", "403")


@pytest.mark.parametrize(("path", "method"), ENDPOINTS)
def test_malformed_request_is_answered_as_described(
    service: Service, description: dict[str, Any], path: str, method: str
) -> None:
    with service.connect() as connection:
        connection.putrequest(method.upper(), path, skip_host=True)
        connection.endheaders()
        answer = read_answer(connection)
    media_type, _, _ = answer.headers["content-type"].partition(";")

    assert answer.status == 400
    answers = description["paths"][path][method]["responses"]
    assert media_type in answers["400"]["content"]


def test_running_service_gives_the_same_description(service: Service, description: dict[str, Any]) -> None:
    assert service.get("/openapi.json").document == description


@pytest.mark.parametrize(
    ("options", "problem"),
    [
        ("", "required"),
        ("serve --port 65536", "from 0 to 65535"),
        ("serve --port x", "--port"),
        ("serve --origin example.com", "not the address of a web page"),
        ("serve --origin file:///page.html", "not the address of a web page"),
        ("serve --max-pages 0", "at least 1"),
        ("serve --max-seconds 10000000", "max_seconds must be"),
        ("serve --host 192.0.2.1", "cannot listen on 192.0.2.1"),
        ("serve --host missing.invalid", "cannot listen on missing.invalid"),
    ],
)
def test_wrong_call(options: str, problem: str) -> None:
    process = run_command(*options.split())

    assert process.returncode == 2
    assert process.stdout == ""
    assert problem in process.stderr
    assert "Traceback" not in process.stderr


def test_port_in_use_is_a_wrong_call(service: Service) -> None:
    process = run_command("serve", "--port", str(service.port))

    assert process.returncode == 2
    assert "cannot listen" in process.stderr
