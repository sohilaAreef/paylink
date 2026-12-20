
from abc import ABC, abstractmethod

from app.shared.types import PaymentStatus


class PaymentState(ABC):
    """Base class for payment states."""

    @abstractmethod
    def allowed_transitions(self) -> set[PaymentStatus]:
        pass

    def transition_to(self, new_status: PaymentStatus):
        if new_status not in self.allowed_transitions():
            raise ValueError(
                f"Invalid payment transition: {self.__class__.__name__} "
                f"to {new_status.value}"
            )
        return get_state(new_status)


class InitiatedState(PaymentState):
    def allowed_transitions(self):
        return {
            PaymentStatus.FUNDS_HELD,
            PaymentStatus.REJECTED,
        }


class FundsHeldState(PaymentState):
    def allowed_transitions(self):
        return {
            PaymentStatus.SENT_TO_BILLER,
        }


class SentToBillerState(PaymentState):
    def allowed_transitions(self):
        return {
            PaymentStatus.COMPLETED,
            PaymentStatus.FAILED,
            PaymentStatus.UNKNOWN,
        }


class UnknownState(PaymentState):
    def allowed_transitions(self):
        return {
            PaymentStatus.COMPLETED,
            PaymentStatus.FAILED,
        }


class CompletedState(PaymentState):
    def allowed_transitions(self):
        return set()


class FailedState(PaymentState):
    def allowed_transitions(self):
        return set()


class RejectedState(PaymentState):
    def allowed_transitions(self):
        return set()


class RefundedState(PaymentState):
    def allowed_transitions(self):
        return set()


def get_state(status: PaymentStatus) -> PaymentState:
    states = {
        PaymentStatus.INITIATED: InitiatedState,
        PaymentStatus.FUNDS_HELD: FundsHeldState,
        PaymentStatus.SENT_TO_BILLER: SentToBillerState,
        PaymentStatus.COMPLETED: CompletedState,
        PaymentStatus.FAILED: FailedState,
        PaymentStatus.UNKNOWN: UnknownState,
        PaymentStatus.REJECTED: RejectedState,
        PaymentStatus.REFUNDED: RefundedState,
    }

    state_class = states.get(status)

    if state_class is None:
        raise ValueError(f"Unknown payment status: {status}")

    return state_class()
