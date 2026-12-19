import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass

from app.shared.events import EventBus, PaymentCompleted, PaymentFailed

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3


class NotificationService(ABC): 
    """Owner: B. Observer on PaymentCompleted / PaymentFailed. Retry 3x."""

    @abstractmethod
    def send(self, user_id: str, channel: str, message: str) -> bool: ...


@dataclass
class Notification:
    user_id: str
    channel: str
    message: str
    status: str = "PENDING"  # PENDING, SENT, UNDELIVERED
    attempts: int = 0


class RetryingNotificationService(NotificationService):
    """Sends through injected channel senders, retrying up to MAX_ATTEMPTS."""

    def __init__(
        self,
        senders: dict[str, Callable[[str, str], None]],
        store: list[Notification] | None = None,
    ) -> None:
        self._senders = senders
        self.store: list[Notification] = store if store is not None else []

    def send(self, user_id: str, channel: str, message: str) -> bool:
        if channel not in self._senders:
            raise ValueError(f"Unknown notification channel: {channel}")
        notification = Notification(user_id, channel, message)
        self.store.append(notification)
        while notification.attempts < MAX_ATTEMPTS:
            notification.attempts += 1
            try:
                self._senders[channel](user_id, message)
            except Exception:  # noqa: BLE001 - any provider error must trigger a retry
                logger.warning(
                    "%s attempt %d failed for %s",
                    channel,
                    notification.attempts,
                    user_id,
                )
                continue
            notification.status = "SENT"
            return True
        notification.status = "UNDELIVERED"
        return False

    def subscribe_to(self, bus: EventBus) -> None:
        bus.subscribe(PaymentCompleted, self.on_completed)
        bus.subscribe(PaymentFailed, self.on_failed)

    def on_completed(self, event: PaymentCompleted) -> None:
        message = f"تم دفع فاتورتك بنجاح. رقم العملية {event.payment_id}"
        for channel in ("sms", "push"):
            self.send(event.wallet_id, channel, message)

    def on_failed(self, event: PaymentFailed) -> None:
        message = f"فشل الدفع: {event.reason}. تم تحرير المبلغ."
        for channel in ("sms", "push"):
            self.send(event.wallet_id, channel, message)
