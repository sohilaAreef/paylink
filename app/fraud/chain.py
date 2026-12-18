from abc import ABC, abstractmethod
from typing import Optional

from app.shared.types import PaymentRequest


class FraudRule(ABC):
    """Owner: A. Chain of Responsibility."""

    @abstractmethod
    def check(self, request: PaymentRequest) -> Optional[str]:
        """Return None if OK, or a rejection reason."""
