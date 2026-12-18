"""Domain events. Notifications and Reconciliation listen to these."""

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class PaymentCompleted:
    payment_id: str
    wallet_id: str
    amount: Decimal
    fee: Decimal


@dataclass(frozen=True)
class PaymentFailed:
    payment_id: str
    wallet_id: str
    reason: str


class EventBus(Protocol):
    def publish(self, event: object) -> None: ...

    def subscribe(self, event_type: type, handler: Callable) -> None: ...
