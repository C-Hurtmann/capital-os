from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from app.repositories.balance import BalanceRepository
from app.repositories.credit_limit import CreditLimitRepository


@pytest.fixture
def balance_repository(dependency_overrides: dict) -> Mock:
    repository = Mock(spec=BalanceRepository)
    dependency_overrides[BalanceRepository.get_repository] = lambda: repository
    return repository


@pytest.fixture
def credit_repository(dependency_overrides: dict) -> Mock:
    repository = Mock(spec=CreditLimitRepository)
    dependency_overrides[CreditLimitRepository.get_repository] = lambda: repository
    return repository


def test_get_balance_returns_own_and_credit_funds(
    client: TestClient, balance_repository: Mock, credit_repository: Mock
) -> None:
    fetched_at = datetime(2026, 11, 4, 6, tzinfo=UTC)

    balance_repository.get_snapshot.return_value = SimpleNamespace(
        bank_balance_minor=7_000_000,
        fetched_at=fetched_at,
    )

    credit_repository.get_current.return_value = SimpleNamespace(
        credit_limit_minor=5_000_000,
    )

    response = client.get("/api/v1/balance")

    assert response.status_code == 200
    assert response.json() == {
        "bankBalanceMinor": 7_000_000,
        "ownFundsMinor": 2_000_000,
        "creditUsedMinor": 0,
        "fetchedAt": "2026-11-04T06:00:00Z",
    }

    balance_repository.get_snapshot.assert_called_once_with("monobank-main")
    credit_repository.get_current.assert_called_once_with("monobank-main")


@pytest.mark.parametrize(
    (
        "bank_balance",
        "credit_limit",
        "expected_own",
        "expected_credit",
    ),
    [
        pytest.param(
            3_000_000,
            5_000_000,
            0,
            2_000_000,
            id="credit-used",
        ),
        pytest.param(
            1_000_000,
            None,
            None,
            None,
            id="credit-limit-not-set",
        ),
        pytest.param(
            1_000_000,
            0,
            1_000_000,
            0,
            id="credit-limit-zero",
        ),
        pytest.param(
            -100_000,
            5_000_000,
            None,
            None,
            id="negative-bank-balance",
        ),
    ],
)
def test_get_balance_breakdown(
    client: TestClient,
    balance_repository: Mock,
    credit_repository: Mock,
    bank_balance: int,
    credit_limit: int | None,
    expected_own: int | None,
    expected_credit: int | None,
) -> None:
    balance_repository.get_snapshot.return_value = SimpleNamespace(
        bank_balance_minor=bank_balance,
        fetched_at=datetime(2026, 11, 4, 6, tzinfo=UTC),
    )

    credit_repository.get_current.return_value = (
        SimpleNamespace(credit_limit_minor=credit_limit)
        if credit_limit is not None
        else None
    )

    response = client.get("/api/v1/balance")

    assert response.status_code == 200
    assert response.json() == {
        "bankBalanceMinor": bank_balance,
        "ownFundsMinor": expected_own,
        "creditUsedMinor": expected_credit,
        "fetchedAt": "2026-11-04T06:00:00Z",
    }


def test_get_balance_without_snapshot_returns_503(
    client: TestClient, balance_repository: Mock, credit_repository: Mock
) -> None:
    balance_repository.get_snapshot.return_value = None

    response = client.get("/api/v1/balance")

    assert response.status_code == 503
    assert response.headers["content-type"] == ("application/problem+json")

    body = response.json()

    assert set(body) == {
        "type",
        "title",
        "status",
        "detail",
        "requestId",
    }
    assert body["type"] == "about:blank"
    assert body["title"] == "Service Unavailable"
    assert body["status"] == 503
    assert body["detail"] == ("Bank balance snapshot is unavailable")
    UUID(body["requestId"])

    balance_repository.get_snapshot.assert_called_once_with("monobank-main")
    credit_repository.get_current.assert_not_called()


@pytest.mark.parametrize(
    "failed_repository",
    ["balance", "credit"],
)
def test_get_balance_dynamodb_unavailable_returns_503(
    error_client: TestClient,
    balance_repository: Mock,
    credit_repository: Mock,
    failed_repository: str,
) -> None:
    balance_repository.get_snapshot.return_value = SimpleNamespace(
        bank_balance_minor=7_000_000,
        fetched_at=datetime(2026, 11, 4, 6, tzinfo=UTC),
    )

    credit_repository.get_current.return_value = SimpleNamespace(
        credit_limit_minor=5_000_000,
    )

    error = ClientError(
        {
            "Error": {
                "Code": "ProvisionedThroughputExceededException",
                "Message": "Throughput exceeded",
            }
        },
        "GetItem",
    )

    if failed_repository == "balance":
        balance_repository.get_snapshot.side_effect = error
    else:
        credit_repository.get_current.side_effect = error

    response = error_client.get("/api/v1/balance")

    assert response.status_code == 503
    assert response.headers["content-type"] == ("application/problem+json")

    body = response.json()
    assert body["title"] == "Service Unavailable"
    assert body["status"] == 503
    assert body["detail"] == ("Balance storage is temporarily unavailable")
    assert "Throughput exceeded" not in response.text


@pytest.mark.parametrize(
    "failed_repository",
    ["balance", "credit"],
)
def test_get_balance_unexpected_error_returns_500(
    error_client: TestClient,
    balance_repository: Mock,
    credit_repository: Mock,
    failed_repository: str,
) -> None:
    balance_repository.get_snapshot.return_value = SimpleNamespace(
        bank_balance_minor=7_000_000,
        fetched_at=datetime(2026, 11, 4, 6, tzinfo=UTC),
    )

    credit_repository.get_current.return_value = SimpleNamespace(
        credit_limit_minor=5_000_000,
    )

    error_message = "Internal database connection details"

    if failed_repository == "balance":
        balance_repository.get_snapshot.side_effect = RuntimeError(error_message)
    else:
        credit_repository.get_current.side_effect = RuntimeError(error_message)

    response = error_client.get("/api/v1/balance")

    assert response.status_code == 500
    assert response.headers["content-type"] == ("application/problem+json")

    body = response.json()

    assert body["type"] == "about:blank"
    assert body["title"] == "Internal Server Error"
    assert body["status"] == 500
    assert body["detail"] == "An unexpected error occurred"
    UUID(body["requestId"])

    assert error_message not in response.text
