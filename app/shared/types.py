"""Shared types used by all modules. Money is ALWAYS Decimal, never float."""
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Optional


class PaymentStatus(str, Enum):
    INITIATED = "Initiated"
    FUNDS_HELD = "FundsHeld"
    SENT_TO_BILLER = "SentToBiller"
    COMPLETED = "Completed"
    FAILED = "Failed"
    UNKNOWN = "Unknown"
    REJECTED = "Rejected"
    REFUNDED = "Refunded"


@dataclass(frozen=True)
class Biller:
    id: str
    name: str
    service_type: str  # electricity | water | mobile | internet
    min_amount: Decimal
    max_amount: Decimal
    active: bool = True


@dataclass(frozen=True)
class BillInquiry:
    biller_id: str
    amount_due: Decimal
    reference: str


@dataclass(frozen=True)
class PaymentRequest:
    idempotency_key: str
    wallet_id: str
    biller_id: str
    amount: Decimal
    inputs: dict = field(default_factory=dict)  # e.g. meter_number
    agent_id: Optional[str] = None


@dataclass(frozen=True)
class BillerResponse:
    status: str  # "paid" | "refused" | "accepted" | "unknown"
    biller_reference: Optional[str] = None
    error_code: Optional[str] = None


@dataclass(frozen=True)
class PaymentResult:
    payment_id: str
    status: PaymentStatus
    message: str = ""
