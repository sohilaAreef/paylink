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


class InProcessEventBus:
    """Simple synchronous bus. Replace with the Redis broker later (ADR 0002)."""

    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable]] = {}

    def subscribe(self, event_type: type, handler: Callable) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event: object) -> None:
        for handler in self._handlers.get(type(event), []):
            handler(event)
