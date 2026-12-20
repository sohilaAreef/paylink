
import time
from decimal import Decimal

from app.integration.adapter import BillerAdapter
from app.shared.types import (
    BillerResponse,
    BillInquiry,
    PaymentRequest,
)


class StubBillerAdapter(BillerAdapter):
    def __init__(
        self,
        outcome: str = "accepted",
        delay_seconds: float = 0,
    ):
        self.outcome = outcome
        self.delay_seconds = delay_seconds
        self.responses = {}

    def inquire(self, biller_id: str, inputs: dict) -> BillInquiry:
        return BillInquiry(
            biller_id=biller_id,
            amount_due=Decimal(str(inputs.get("amount_due", "0"))),
            reference=str(inputs.get("reference", "")),
        )

    def pay(self, request: PaymentRequest) -> BillerResponse:
        time.sleep(self.delay_seconds)

        response = BillerResponse(
            status=self.outcome,
            biller_reference=request.idempotency_key,
        )

        self.responses[request.idempotency_key] = response
        return response

    def query_status(self, payment_reference: str) -> BillerResponse:
        return self.responses.get(
            payment_reference,
            BillerResponse(status="unknown"),
        )


class StubBillerFactory:
    def __init__(self):
        self.adapters = {}

    def get(self, biller_id: str) -> StubBillerAdapter:
        if biller_id not in self.adapters:
            self.adapters[biller_id] = StubBillerAdapter()

        return self.adapters[biller_id]

    def configure(
        self,
        biller_id: str,
        outcome: str = "paid",
        delay_seconds: float = 0,
    ) -> None:
        self.adapters[biller_id] = StubBillerAdapter(
            outcome=outcome,
            delay_seconds=delay_seconds,
        )