"""The running services that several tests use."""

import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from running import Service, run_service

if TYPE_CHECKING:
    from collections.abc import Iterator


@pytest.fixture(scope="session")
def service() -> Iterator[Service]:
    """Runs the service with its defaults."""
    with run_service() as running:
        yield running


@pytest.fixture(scope="session")
def prepared_command() -> tuple[str, ...]:
    """Starts the service with the prepared answers of `serve_answers`."""
    return sys.executable, str(Path(__file__).with_name("serve_answers.py"))


@pytest.fixture(scope="session")
def prepared_service(prepared_command: tuple[str, ...]) -> Iterator[Service]:
    """Runs the service with prepared answers."""
    with run_service(command=prepared_command) as running:
        yield running
