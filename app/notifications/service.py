from abc import ABC, abstractmethod


class NotificationService(ABC):
    """Owner: B. Observer on PaymentCompleted / PaymentFailed. Retry 3x."""

    @abstractmethod
    def send(self, user_id: str, channel: str, message: str) -> bool: ...
