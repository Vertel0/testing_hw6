from typing import Iterable, Optional, Union

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    def __init__(
        self,
        auth_source: Union[IAuthorizationSource, str],
        data_source: Optional[IAccountDataSource],
    ) -> None:
        if isinstance(auth_source, str):
            if data_source is not None:
                raise ValueError(
                    "data_source must be None when auth_source is a URL string"
                )
            base_api_client = ApiClient(auth_source)
            self.account_manager = AccountManager(base_api_client, base_api_client)
        else:
            if data_source is None:
                raise OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            self.account_manager = AccountManager(auth_source, data_source)

    # Для тестов только, не использовать в производственном коде
    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    @staticmethod
    def _handle_exceptions(
        exceptions: Iterable[OperationException],
        raise_codes: tuple[int, ...],
    ) -> None:
        for oe in exceptions:
            if oe.response.code in raise_codes:
                raise oe
            print(oe)

    def register(self, login: str, password: str) -> Optional[Account]:
        size = len(list(self.account_manager.get_exceptions()))
        account = self.account_manager.register(login, password)
        if account is None:
            exs = list(self.account_manager.get_exceptions())[size:]
            self._handle_exceptions(
                exs,
                (
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.ALREADY_INITIATED,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.CONNECTION_ERROR,
                ),
            )
        return account

    def login(self, login: str, password: str) -> Optional[Account]:
        size = len(list(self.account_manager.get_exceptions()))
        account = self.account_manager.login(login, password)
        if account is None:
            exs = list(self.account_manager.get_exceptions())[size:]
            self._handle_exceptions(
                exs,
                (
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.CONNECTION_ERROR,
                    OperationResponse.ALREADY_LOGGED,
                    OperationResponse.NO_USER_INCORRECT_PASSWORD,
                ),
            )
        return account

    def logout(self, account: Account) -> bool:
        size = len(list(self.account_manager.get_exceptions()))
        result = self.account_manager.logout(account)
        if not result:
            exs = list(self.account_manager.get_exceptions())[size:]
            self._handle_exceptions(
                exs,
                (
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.NULL_ARGUMENT,
                    OperationResponse.NOT_LOGGED,
                    OperationResponse.INCORRECT_SESSION,
                    OperationResponse.CONNECTION_ERROR,
                ),
            )
        return result

    @staticmethod
    def _extract_balance(response: OperationResponse) -> float:
        if response.code == OperationResponse.SUCCEED:
            return float(response.body)
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._extract_balance(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._extract_balance(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._extract_balance(account.deposit(amount))
