"""The service that most tests share."""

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
