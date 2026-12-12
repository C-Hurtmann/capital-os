from copy import deepcopy
from typing import Any

import pytest

from app.auth.pre_sign_up import lambda_handler


def test_admin_create_user_returns_unchanged_event() -> None:
    event = {
        "triggerSource": "PreSignUp_AdminCreateUser",
        "request": {"userAttributes": {"email": "user@example.com"}},
        "response": {
            "autoConfirmUser": False,
            "autoVerifyEmail": False,
            "autoVerifyPhone": False,
        },
    }
    original = deepcopy(event)

    result = lambda_handler(event, None)

    assert result == original
    assert event == original


@pytest.mark.parametrize(
    "event",
    [
        pytest.param({"triggerSource": "PreSignUp_SignUp"}, id="self-registration"),
        pytest.param(
            {"triggerSource": "PreSignUp_ExternalProvider"}, id="external-provider"
        ),
        pytest.param({"triggerSource": "PreSignUp_Unknown"}, id="unknown-source"),
        pytest.param({"triggerSource": None}, id="null-source"),
        pytest.param({}, id="missing-source"),
    ],
)
def test_rejects_non_admin_registration(event: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="^User registration is disabled$"):
        lambda_handler(event, None)
