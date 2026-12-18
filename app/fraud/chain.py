from abc import ABC, abstractmethod

from app.shared.types import PaymentRequest


class FraudRule(ABC):
    """Owner: A. Chain of Responsibility."""

    @abstractmethod
    def check(self, request: PaymentRequest) -> str | None:
        """Return None if OK, or a rejection reason."""
