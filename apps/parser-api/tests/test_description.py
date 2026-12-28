"""Tests of the command: the description of the service, and wrong calls."""

import json
import subprocess
from typing import Any

import pytest
from running import COMMAND, Service

STATUSES = {
    "complete": "Complete",
    "incomplete": "Incomplete",
    "ambiguous": "Ambiguous",
    "unknown_layout": "UnknownLayout",
    "no_readable_text": "NoReadableText",
    "unreadable_file": "UnreadableFile",
}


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
    answers = description["paths"]["/parse"]["post"]["responses"]
    result = answers["200"]["content"]["application/json"]["schema"]
    models = description["components"]["schemas"]

    references = {status: f"#/components/schemas/{name}" for status, name in STATUSES.items()}
    assert result["discriminator"] == {"propertyName": "status", "mapping": references}
    assert [option["$ref"] for option in result["oneOf"]] == list(references.values())
    for status, name in STATUSES.items():
        assert models[name]["properties"]["status"]["const"] == status
        # The JSON always has every field.
        assert set(models[name]["required"]) == set(models[name]["properties"])
    assert models["Complete"]["properties"]["data"]["type"] == "object"
    assert models["Complete"]["properties"]["data"]["additionalProperties"] is True


def test_description_covers_the_request_and_the_refusals(description: dict[str, Any]) -> None:
    parse = description["paths"]["/parse"]["post"]

    assert list(parse["requestBody"]["content"]) == ["application/pdf"]
    assert {parameter["name"]: parameter["schema"]["default"] for parameter in parse["parameters"]} == {
        "max_megabytes": 10,
        "max_pages": 250,
        "max_seconds": 60,
        "max_memory_megabytes": 1024,
    }
    assert set(parse["responses"]) == {"200", "400", "403", "408", "413", "415", "422", "500"}


def test_running_service_gives_the_same_description(service: Service, description: dict[str, Any]) -> None:
    assert service.request("GET", "/openapi.json").document == description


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
