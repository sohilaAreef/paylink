from abc import ABC, abstractmethod

from app.shared.types import PaymentRequest, PaymentResult


class PaymentService(ABC):
    """Owner: A. Orchestrates: fraud -> hold -> biller -> capture/release."""

    @abstractmethod
    def pay(self, request: PaymentRequest) -> PaymentResult: ...

    @abstractmethod
    def get(self, payment_id: str) -> PaymentResult: ...
