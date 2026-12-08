import socket
from typing import Any
from urllib.parse import urlparse

import requests

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse


class ApiClient(IAccountDataSource, IAuthorizationSource):
    TIMEOUT: float = 10.0

    def __init__(self, url: str) -> None:
        self.connection_uri = url

    def _post(self, endpoint: str, payload: dict[str, Any]) -> OperationResponse:
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post(
                f"{self.connection_uri}{endpoint}",
                json=payload,
                headers=headers,
                timeout=self.TIMEOUT,
            )
            response.raise_for_status()
            return OperationResponse.from_string(response.text)
        except requests.ConnectionError as ce:
            return OperationResponse(OperationResponse.CONNECTION_ERROR, str(ce))
        except Exception as e:
            return OperationResponse(OperationResponse.UNDEFINED_ERROR, str(e))

    def withdraw(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/withdraw",
            {"login": login, "session": session, "amount": balance},
        )

    def deposit(self, login: str, session: int, balance: float) -> OperationResponse:
        return self._post(
            "/account/deposit",
            {"login": login, "session": session, "amount": balance},
        )

    def get_balance(self, login: str, session: int) -> OperationResponse:
        return self._post(
            "/account/balance",
            {"login": login, "session": session},
        )

    def register(self, login: str, password: str) -> OperationResponse:
        return self._post(
            "/register",
            {"login": login, "password": password},
        )

    def ping(self, host: str, retry_count: int) -> bool:
        parsed = urlparse(host if "://" in host else f"http://{host}")
        hostname = parsed.hostname or host
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        attempts = max(1, retry_count)
        for _ in range(attempts):
            try:
                with socket.create_connection((hostname, port), timeout=self.TIMEOUT):
                    return True
            except OSError:
                continue
        return False

    def login(self, login: str, password: str) -> OperationResponse:
        return self._post(
            "/login",
            {"login": login, "password": password},
        )

    def logout(self, login: str, active_session: int) -> OperationResponse:
        return self._post(
            "/account/logout",
            {"login": login, "session": active_session},
        )
