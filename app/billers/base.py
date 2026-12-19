from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from typing import Protocol


class BillerStatus(str, Enum):
    PAID = "PAID"
    REFUSED = "REFUSED"
    PENDING = "PENDING"    # TopUpNet: accepted, waiting for callback
    UNKNOWN = "UNKNOWN"    # timeout


@dataclass(frozen=True)
class Inquiry:
    account_ref: str
    amount: Decimal


@dataclass(frozen=True)
class BillerResult:
    status: BillerStatus
    biller_ref: str | None = None
    reason: str | None = None   # clear text for the SMS


class BillerAdapter(Protocol):
    code: str
    def inquire(self, account_ref: str) -> Inquiry: ...
    def pay(self, payment_ref: str, account_ref: str, amount: Decimal) -> BillerResult: ...
