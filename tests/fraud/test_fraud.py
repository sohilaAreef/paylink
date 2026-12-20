
from datetime import datetime, timedelta
from decimal import Decimal

from app.shared.types import PaymentRequest
from app.fraud.chain import (
    FraudConfig,
    FraudDataProvider,
    BlockedAccountRule,
    AmountLimitRule,
    DailyLimitRule,
    VelocityRule,
    FraudChain,
)


def make_request(amount="100.00"):
    return PaymentRequest(
        idempotency_key="key-1",
        wallet_id="wallet-1",
        biller_id="electroco",
        amount=Decimal(amount),
    )


def make_provider(
    blocked=False,
    verification="Basic",
    daily_total=Decimal("0.00"),
    recent_payments=None,
):
    blocked_accounts = {"wallet-1"} if blocked else set()
    payments = recent_payments or []

    provider = FraudDataProvider(
        is_blocked=lambda wallet_id: wallet_id in blocked_accounts,
        get_verification=lambda wallet_id: verification,
        get_daily_total=lambda wallet_id: daily_total,
        get_recent_payments=lambda wallet_id: payments,
        block_account=lambda wallet_id, duration_minutes=10: blocked_accounts.add(wallet_id),
    )

    return provider, blocked_accounts


def test_blocked_account_is_rejected():
    provider, _ = make_provider(blocked=True)
    rule = BlockedAccountRule(provider)

    assert rule.check(make_request()) == "Account is blocked"


def test_active_account_is_accepted():
    provider, _ = make_provider()
    rule = BlockedAccountRule(provider)

    assert rule.check(make_request()) is None


def test_amount_below_minimum_is_rejected():
    rule = AmountLimitRule()

    assert rule.check(make_request("4.00")) is not None


def test_amount_above_maximum_is_rejected():
    rule = AmountLimitRule()

    assert rule.check(make_request("10001.00")) is not None


def test_amount_within_limits_is_accepted():
    rule = AmountLimitRule()

    assert rule.check(make_request("100.00")) is None


def test_basic_daily_limit_is_5000():
    provider, _ = make_provider(
        verification="Basic",
        daily_total=Decimal("4900.00"),
    )
    rule = DailyLimitRule(provider)

    assert rule.check(make_request("200.00")) == "Daily payment limit exceeded"


def test_verified_daily_limit_is_30000():
    provider, _ = make_provider(
        verification="Verified",
        daily_total=Decimal("29000.00"),
    )
    rule = DailyLimitRule(provider)

    assert rule.check(make_request("2000.00")) == "Daily payment limit exceeded"


def test_daily_payment_within_limit_is_accepted():
    provider, _ = make_provider(
        verification="Basic",
        daily_total=Decimal("1000.00"),
    )
    rule = DailyLimitRule(provider)

    assert rule.check(make_request("500.00")) is None


def test_sixth_payment_within_one_minute_is_rejected():
    now_time = datetime(2026, 12, 19, 12, 0, 0)

    recent_payments = [
        now_time - timedelta(seconds=10),
        now_time - timedelta(seconds=20),
        now_time - timedelta(seconds=30),
        now_time - timedelta(seconds=40),
        now_time - timedelta(seconds=50),
    ]

    provider, blocked_accounts = make_provider(
        recent_payments=recent_payments
    )

    rule = VelocityRule(provider, clock=lambda: now_time)

    result = rule.check(make_request())

    assert result == "Velocity limit exceeded"
    assert "wallet-1" in blocked_accounts


def test_velocity_rule_allows_five_or_fewer_payments():
    now_time = datetime(2026, 12, 19, 12, 0, 0)

    recent_payments = [
        now_time - timedelta(seconds=10),
        now_time - timedelta(seconds=20),
        now_time - timedelta(seconds=30),
    ]

    provider, _ = make_provider(
        recent_payments=recent_payments
    )

    rule = VelocityRule(provider, clock=lambda: now_time)

    assert rule.check(make_request()) is None


def test_fraud_chain_stops_at_first_rejected_rule():
    provider, _ = make_provider(blocked=True)

    chain = FraudChain([
        BlockedAccountRule(provider),
        AmountLimitRule(),
    ])

    assert chain.check(make_request()) == "Account is blocked"


def test_fraud_chain_accepts_valid_request():
    provider, _ = make_provider()

    chain = FraudChain([
        BlockedAccountRule(provider),
        AmountLimitRule(),
        DailyLimitRule(provider),
    ])

    assert chain.check(make_request()) is None
