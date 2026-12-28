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


@pytest.fixture
def prepared_service() -> Iterator[Service]:
    """Runs the service with the prepared answers of `serve_answers`."""
    with run_service(command=(sys.executable, Path(__file__).with_name("serve_answers.py"))) as running:
        yield running
