from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from typing import Callable
from app.shared.types import PaymentRequest


class FraudRule(ABC):
    """Owner: A. Chain of Responsibility."""

    @abstractmethod
    def check(self, request: PaymentRequest) -> str | None:
        """Return None if OK, or a rejection reason."""
# Fraud rules configuration
class FraudConfig:
    BASIC_DAILY_LIMIT = Decimal("5000.00")
    VERIFIED_DAILY_LIMIT = Decimal("30000.00")
    MIN_AMOUNT = Decimal("5.00")
    MAX_AMOUNT = Decimal("10000.00")
    MAX_PAYMENTS_PER_MINUTE = 5
    BLOCK_DURATION_MINUTES = 10


# Provides data required by fraud rules
class FraudDataProvider:
    def __init__(
        self,
        is_blocked: Callable[[str], bool],
        get_verification: Callable[[str], str],
        get_daily_total: Callable[[str], Decimal],
        get_recent_payments: Callable[[str], list[datetime]],
        block_account: Callable[[str, int], None],
    ):
        self.is_blocked = is_blocked
        self.get_verification = get_verification
        self.get_daily_total = get_daily_total
        self.get_recent_payments = get_recent_payments
        self.block_account = block_account


# Rule 1: Blocked account
class BlockedAccountRule(FraudRule):
    def __init__(self, provider: FraudDataProvider):
        self.provider = provider

    def check(self, request: PaymentRequest) -> str | None:
        if self.provider.is_blocked(request.wallet_id):
            return "Account is blocked"
        return None


# Rule 2: Minimum and maximum amount
class AmountLimitRule(FraudRule):
    def check(self, request: PaymentRequest) -> str | None:
        if request.amount < FraudConfig.MIN_AMOUNT:
            return "Payment amount is below minimum limit"

        if request.amount > FraudConfig.MAX_AMOUNT:
            return "Payment amount exceeds maximum limit"

        return None


# Rule 3: Daily payment limit
class DailyLimitRule(FraudRule):
    def __init__(self, provider: FraudDataProvider):
        self.provider = provider

    def check(self, request: PaymentRequest) -> str | None:
        verification = self.provider.get_verification(request.wallet_id)

        limit = (
            FraudConfig.VERIFIED_DAILY_LIMIT
            if verification.lower() == "verified"
            else FraudConfig.BASIC_DAILY_LIMIT
        )

        daily_total = self.provider.get_daily_total(request.wallet_id)

        if daily_total + request.amount > limit:
            return "Daily payment limit exceeded"

        return None


# Rule 4: Payment velocity
class VelocityRule(FraudRule):
    def __init__(self, provider: FraudDataProvider, clock: Callable):
        self.provider = provider
        self.clock = clock

    def check(self, request: PaymentRequest) -> str | None:
        now_time = self.clock()

        recent = [
            payment_time
            for payment_time in self.provider.get_recent_payments(request.wallet_id)
            if (now_time - payment_time).total_seconds() <= 60
        ]

        if len(recent) >= FraudConfig.MAX_PAYMENTS_PER_MINUTE:
            self.provider.block_account(
            request.wallet_id,
            FraudConfig.BLOCK_DURATION_MINUTES
            )
            return "Velocity limit exceeded"

        return None


# Chain of Responsibility
class FraudChain:
    def __init__(self, rules: list[FraudRule]):
        self.rules = rules

    def check(self, request: PaymentRequest) -> str | None:
        for rule in self.rules:
            reason = rule.check(request)

            if reason is not None:
                return reason

        return None
