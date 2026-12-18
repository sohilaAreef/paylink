from abc import ABC, abstractmethod

from app.shared.types import BillerResponse, BillInquiry, PaymentRequest


class BillerAdapter(ABC):
    """Owner: B. One adapter per biller; hides its protocol."""

    @abstractmethod
    def inquire(self, biller_id: str, inputs: dict) -> BillInquiry: ...

    @abstractmethod
    def pay(self, request: PaymentRequest) -> BillerResponse: ...

    @abstractmethod
    def query_status(self, payment_reference: str) -> BillerResponse: ...


class BillerAdapterFactory(ABC):
    @abstractmethod
    def get(self, biller_id: str) -> BillerAdapter: ...
