from dataclasses import replace
from datetime import UTC, date, datetime
from unittest.mock import Mock
from uuid import UUID

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from fastapi.testclient import TestClient

from app.constants import MAX_SAFE_INTEGER
from app.repositories.transactions import TransactionRepository
from app.services.spending import (
    SpendingCategory,
    SpendingResult,
    SpendingService,
)

ENDPOINT = "/api/v1/spending/categories"


def make_result(
    categories: tuple[SpendingCategory, ...] = (
        SpendingCategory("groceries", 4000),
        SpendingCategory("dining", 2000),
    ),
) -> SpendingResult:
    return SpendingResult(
        from_date=date(2026, 11, 1),
        to_date=date(2026, 11, 10),
        computed_at=datetime(2026, 11, 10, 12, tzinfo=UTC),
        total_minor=sum(item.amount_minor for item in categories),
        categories=categories,
    )


@pytest.fixture
def service(
    dependency_overrides: dict,
) -> Mock:
    service = Mock(spec=SpendingService)
    dependency_overrides[SpendingService] = lambda: service
    return service


def test_get_spending_categories(error_client: TestClient, service: Mock) -> None:
    service.get_current.return_value = make_result()

    response = error_client.get(ENDPOINT)

    assert response.status_code == 200
    assert response.json() == {
        "from": "2026-11-01",
        "to": "2026-11-10",
        "computedAt": "2026-11-10T12:00:00Z",
        "timeZone": "Europe/Kyiv",
        "currency": "UAH",
        "totalMinor": 6000,
        "categories": [
            {"id": "groceries", "amountMinor": 4000},
            {"id": "dining", "amountMinor": 2000},
        ],
    }

    service.get_current.assert_called_once_with()


def test_empty_spending(error_client: TestClient, service: Mock) -> None:
    service.get_current.return_value = make_result(())

    response = error_client.get(ENDPOINT)

    assert response.status_code == 200
    assert response.json()["totalMinor"] == 0
    assert response.json()["categories"] == []


@pytest.mark.parametrize(
    "invalid_result",
    [
        replace(make_result(), total_minor=999),
        replace(
            make_result(),
            categories=(
                SpendingCategory("groceries", 4000),
                SpendingCategory("groceries", 2000),
            ),
        ),
        make_result(
            (
                SpendingCategory("unknown_id", 4000),
                SpendingCategory("dining", 2000),
            )
        ),
        make_result(
            (
                SpendingCategory("groceries", 0),
                SpendingCategory("dining", 2000),
            )
        ),
        make_result(
            (
                SpendingCategory("dining", 2000),
                SpendingCategory("groceries", 4000),
            )
        ),
        replace(make_result(), total_minor=MAX_SAFE_INTEGER + 1),
        replace(make_result(), from_date=date(2026, 10, 1)),
    ],
)
def test_invalid_result_returns_500(
    error_client: TestClient,
    service: Mock,
    invalid_result: SpendingResult,
) -> None:
    service.get_current.return_value = invalid_result

    response = error_client.get(ENDPOINT)

    assert response.status_code == 500
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["title"] == "Internal Server Error"


@pytest.mark.parametrize(
    "error",
    [
        ClientError(
            {
                "Error": {
                    "Code": "ProvisionedThroughputExceededException",
                    "Message": "Throughput exceeded",
                }
            },
            "Query",
        ),
        EndpointConnectionError(endpoint_url="http://localhost:8000"),
    ],
)
def test_storage_failure_returns_503(
    error_client: TestClient, service: Mock, error: Exception
) -> None:
    service.get_current.side_effect = error

    response = error_client.get(ENDPOINT)

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"

    body = response.json()

    assert body["status"] == 503
    assert body["title"] == "Service Unavailable"
    assert body["detail"] == "Spending storage is temporarily unavailable"

    UUID(body["requestId"])


def test_fastapi_dependency_injection(
    client: TestClient, dependency_overrides: dict
) -> None:
    repository = Mock(spec=TransactionRepository)
    repository.query_period.return_value = []

    dependency_overrides[TransactionRepository.get_repository] = lambda: repository

    response = client.get(ENDPOINT)

    assert response.status_code == 200
    assert response.json()["totalMinor"] == 0
    assert response.json()["categories"] == []

    repository.query_period.assert_called_once()
