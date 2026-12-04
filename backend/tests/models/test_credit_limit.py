from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.models.credit_limit import CreditLimit


def test_credit_limit_accepts_zero() -> None:
    credit_limit = CreditLimit(
        account_id="monobank-main",
        credit_limit_minor=0,
        effective_from=datetime(2026, 11, 2, tzinfo=UTC),
    )

    assert credit_limit.credit_limit_minor == 0


@pytest.mark.parametrize(
    ("account_id", "amount", "effective_from", "field"),
    [
        pytest.param(
            "monobank-main",
            -100,
            datetime(2026, 11, 2, tzinfo=UTC),
            "credit_limit_minor",
            id="negative-amount",
        ),
        pytest.param(
            "monobank-main",
            100_000,
            datetime(2026, 11, 2),
            "effective_from",
            id="missing-timezone",
        ),
        pytest.param(
            "",
            100_000,
            datetime(2026, 11, 2, tzinfo=UTC),
            "account_id",
            id="empty-account-id",
        ),
    ],
)
def test_credit_limit_rejects_invalid_fields(
    account_id: str,
    amount: int,
    effective_from: datetime,
    field: str,
) -> None:
    with pytest.raises(ValidationError) as error:
        CreditLimit(
            account_id=account_id,
            credit_limit_minor=amount,
            effective_from=effective_from,
        )

    assert [item["loc"] for item in error.value.errors()] == [(field,)]
