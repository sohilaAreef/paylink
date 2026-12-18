from abc import ABC, abstractmethod
from decimal import Decimal

from app.shared.types import Biller


class FeeStrategy(ABC):
    """Owner: B. Fixed / percentage / tiered / promotion. Values from config."""

    @abstractmethod
    def calculate(self, amount: Decimal, biller: Biller) -> Decimal: ...


class CommissionCalculator(ABC):
    @abstractmethod
    def commission(self, fee: Decimal) -> Decimal:
        """Agent commission = 40% of fee (from config)."""
