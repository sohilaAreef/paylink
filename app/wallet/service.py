from abc import ABC, abstractmethod
from decimal import Decimal


class WalletService(ABC):
    """Owner: A. Balance = sum of ledger entries (never overwrite)."""

    @abstractmethod
    def hold(self, wallet_id: str, amount: Decimal, payment_id: str) -> None: ...

    @abstractmethod
    def capture(self, payment_id: str) -> None: ...

    @abstractmethod
    def release(self, payment_id: str) -> None: ...

    @abstractmethod
    def credit(self, wallet_id: str, amount: Decimal, reason: str) -> None: ...

    @abstractmethod
    def top_up(self, wallet_id: str, amount: Decimal) -> None: ...

    @abstractmethod
    def get_balance(self, wallet_id: str) -> tuple[Decimal, Decimal]:
        """Returns (available, held)."""
