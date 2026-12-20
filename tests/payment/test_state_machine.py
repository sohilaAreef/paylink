import pytest

from app.shared.types import PaymentStatus
from app.payment.state_machine import get_state


def test_initiated_to_funds_held_is_allowed():
    state = get_state(PaymentStatus.INITIATED)

    next_state = state.transition_to(PaymentStatus.FUNDS_HELD)

    assert next_state is not None


def test_funds_held_to_sent_to_biller_is_allowed():
    state = get_state(PaymentStatus.FUNDS_HELD)

    next_state = state.transition_to(PaymentStatus.SENT_TO_BILLER)

    assert next_state is not None


def test_sent_to_biller_to_completed_is_allowed():
    state = get_state(PaymentStatus.SENT_TO_BILLER)

    next_state = state.transition_to(PaymentStatus.COMPLETED)

    assert next_state is not None


def test_sent_to_biller_to_unknown_is_allowed():
    state = get_state(PaymentStatus.SENT_TO_BILLER)

    next_state = state.transition_to(PaymentStatus.UNKNOWN)

    assert next_state is not None


def test_completed_to_failed_is_rejected():
    state = get_state(PaymentStatus.COMPLETED)

    with pytest.raises(ValueError):
        state.transition_to(PaymentStatus.FAILED)