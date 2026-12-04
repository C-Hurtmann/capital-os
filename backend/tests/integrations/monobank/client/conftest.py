from collections.abc import Callable, Iterator
from contextlib import ExitStack

import httpx
import pytest

from app.integrations.monobank import MonobankClient


@pytest.fixture
def make_monobank_client() -> Iterator[
    Callable[[Callable[[httpx.Request], httpx.Response]], MonobankClient]
]:
    with ExitStack() as stack:

        def make_client(
            handler: Callable[[httpx.Request], httpx.Response],
        ) -> MonobankClient:
            http_client = stack.enter_context(
                httpx.Client(transport=httpx.MockTransport(handler))
            )
            return MonobankClient("test-token", http_client)

        yield make_client
