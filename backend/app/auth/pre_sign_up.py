from typing import Any


def lambda_handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    if event.get("triggerSource") == "PreSignUp_AdminCreateUser":
        return event

    raise ValueError("User registration is disabled")
