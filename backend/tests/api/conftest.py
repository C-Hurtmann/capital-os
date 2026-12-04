from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def dependency_overrides(
    monkeypatch: pytest.MonkeyPatch,
) -> dict[Callable[..., Any], Callable[..., Any]]:
    overrides = app.dependency_overrides.copy()
    monkeypatch.setattr(app, "dependency_overrides", overrides)
    return overrides


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def error_client() -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
