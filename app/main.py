import logging
import os
from collections import defaultdict
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import RLock
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from app.billers import create_adapter
from app.billers.base import BillerResult, BillerStatus
from app.fees.calculator import FeeCalculator
from app.fees.config import FEE_CONFIG, SERVICE_DEFAULT_RULE
from app.notifications.service import RetryingNotificationService
from app.reconciliation.service import ReconciliationService
from app.shared.events import InProcessEventBus, PaymentCompleted, PaymentFailed

app = FastAPI(title="PayLink", version="2.0.0")
lock = RLock()
calculator = FeeCalculator(FEE_CONFIG)
logger = logging.getLogger(__name__)

SINGLE_MIN, SINGLE_MAX = Decimal(5), Decimal(10000)
DAILY_LIMITS = {"basic": Decimal(5000), "verified": Decimal(30000)}
VELOCITY_MAX = 5
VELOCITY_WINDOW = timedelta(seconds=60)
BLOCK_DURATION = timedelta(minutes=10)
OPEN_STATUSES = {"FundsHeld", "SentToBiller", "Unknown"}


class WalletCreate(BaseModel):
    owner_id: str
    verification: Literal["basic", "verified"] = "basic"
    available: Decimal = Field(default=Decimal(0), ge=0, decimal_places=2)


class TopUp(BaseModel):
    amount: Decimal = Field(gt=0, decimal_places=2)
    source: str = "card"


class BillerCreate(BaseModel):
    id: str
    name: str
    service_type: Literal["electricity", "water", "mobile", "internet"]
    min_amount: Decimal = Decimal(5)
    max_amount: Decimal = Decimal(10000)
    active: bool = True


class InquiryRequest(BaseModel):
    biller_id: str
    reference: str


class PaymentCreate(BaseModel):
    wallet_id: str
    biller_id: str
    amount: Decimal = Field(gt=0, decimal_places=2)
    reference: str
    agent_id: str | None = None


class CallbackRequest(BaseModel):
    payment_reference: str
    outcome: Literal["success", "failed"]


class NotificationRequest(BaseModel):
    wallet_id: str
    channel: Literal["sms", "email", "push"]
    message: str


class ReconciliationRequest(BaseModel):
    biller_id: str
    settlement_csv: str


ledger: dict[str, list[dict]] = defaultdict(list)
wallets: dict[str, dict] = {}
billers: dict[str, dict] = {}
payments: dict[str, dict] = {}
idempotency: dict[str, dict] = {}
notifications: dict[str, dict] = {}
audit: list[dict] = []
reconciliation_reports: list[dict] = []
blocked_accounts: set[str] = set()  # blocked by support, until unblocked
velocity_blocks: dict[str, datetime] = {}  # temporary block: wallet -> end time
payment_times: dict[str, list[datetime]] = defaultdict(list)

billers.update(
    {
        "electroco": {
            "id": "electroco",
            "name": "ElectroCo",
            "service_type": "electricity",
            "min_amount": Decimal(5),
            "max_amount": Decimal(10000),
            "active": True,
        },
        "aquaco": {
            "id": "aquaco",
            "name": "AquaCo",
            "service_type": "water",
            "min_amount": Decimal(5),
            "max_amount": Decimal(10000),
            "active": True,
        },
        "topupnet": {
            "id": "topupnet",
            "name": "TopUpNet",
            "service_type": "mobile",
            "min_amount": Decimal(5),
            "max_amount": Decimal(10000),
            "active": True,
        },
    }
)


def build_adapters() -> dict:
    """Create an adapter for every biller whose URL is set (docker compose sets them).

    Without URLs a payment stays in FundsHeld and is finished by hand or by callback.
    """
    settings: dict = {"billers": {}}
    if url := os.getenv("ELECTROCO_URL"):
        settings["billers"]["electroco"] = {
            "base_url": url,
            "api_secret": os.environ["ELECTROCO_SECRET"],
        }
    if url := os.getenv("AQUACO_URL"):
        settings["billers"]["aquaco"] = {"base_url": url}
    if url := os.getenv("TOPUPNET_URL"):
        settings["billers"]["topupnet"] = {
            "base_url": url,
            "callback_url": os.getenv(
                "TOPUPNET_CALLBACK_URL", "http://app:8000/api/callbacks/topupnet"
            ),
        }
    return {code: create_adapter(code, settings) for code in settings["billers"]}


def simulated_sender(channel: str):
    def send(user_id: str, message: str) -> None:
        logger.info("simulated %s to %s: %s", channel, user_id, message)

    return send


adapters = build_adapters()
bus = InProcessEventBus()
notifier = RetryingNotificationService(
    {channel: simulated_sender(channel) for channel in ("sms", "email", "push")}
)
notifier.subscribe_to(bus)


def now() -> datetime:
    return datetime.now(UTC)


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


def wallet_balances(wallet_id: str) -> tuple[Decimal, Decimal]:
    available = Decimal(0)
    held = Decimal(0)
    for entry in ledger[wallet_id]:
        if entry["movement"] in {"topup", "commission"}:
            available += entry["amount"]
        elif entry["movement"] == "release":
            available += entry["amount"]
            held -= entry["amount"]
        elif entry["movement"] == "hold":
            available -= entry["amount"]
            held += entry["amount"]
        elif entry["movement"] == "capture":
            held -= entry["amount"]
    return money(available), money(held)


def record_audit(actor: str, action: str, target: str, reason: str) -> None:
    audit.append(
        {
            "id": str(uuid4()),
            "actor": actor,
            "action": action,
            "target": target,
            "reason": reason,
            "created_at": now(),
        }
    )


def fee_rule(biller_id: str) -> str:
    biller = billers.get(biller_id)
    if biller is None:
        raise HTTPException(404, "Biller not found")
    if biller_id in FEE_CONFIG["fees"]:
        return biller_id
    return SERVICE_DEFAULT_RULE[biller["service_type"]]


def fee_for(biller_id: str, amount: Decimal) -> Decimal:
    return calculator.fee(fee_rule(biller_id), amount)


def require_wallet(wallet_id: str) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    return wallets[wallet_id]


def add_movement(wallet_id: str, movement: str, amount: Decimal, reason: str) -> None:
    """The only way money moves. Every movement is also audited (NFR-05)."""
    ledger[wallet_id].append({"movement": movement, "amount": money(amount), "reason": reason})
    record_audit("system", f"money_{movement}", wallet_id, reason)


def is_blocked(wallet_id: str) -> bool:
    if wallet_id in blocked_accounts:
        return True
    until = velocity_blocks.get(wallet_id)
    return until is not None and now() < until


def limit_error(wallet_id: str, biller_id: str, amount: Decimal) -> str | None:
    biller = billers[biller_id]
    if amount < max(SINGLE_MIN, biller["min_amount"]) or amount > min(SINGLE_MAX, biller["max_amount"]):
        return "Single payment limit exceeded"
    today = now().date()
    spent = sum(
        (
            p["amount"]
            for p in payments.values()
            if p["wallet_id"] == wallet_id
            and p["created_at"].date() == today
            and p["status"] not in {"Failed", "Refunded"}
        ),
        Decimal(0),
    )
    if spent + amount > DAILY_LIMITS[wallets[wallet_id]["verification"]]:
        return "Daily payment limit exceeded"
    return None


def finish_payment(payment: dict, success: bool, reason: str) -> bool:
    """Capture or release the hold exactly once. Returns False if already closed."""
    with lock:
        if payment["status"] not in OPEN_STATUSES:
            return False
        wallet_id, payment_id = payment["wallet_id"], payment["id"]
        if success:
            add_movement(wallet_id, "capture", payment["total"], payment_id)
            payment["status"] = "Completed"
            if payment["agent_id"] and payment["commission"] > 0:
                add_movement(payment["agent_id"], "commission", payment["commission"], payment_id)
        else:
            add_movement(wallet_id, "release", payment["total"], payment_id)
            payment["status"] = "Failed"
        action = "payment_completed" if success else "payment_failed"
        record_audit(wallet_id, action, payment_id, reason)
    if success:
        bus.publish(PaymentCompleted(payment_id, wallet_id, payment["amount"], payment["fee"]))
    else:
        bus.publish(PaymentFailed(payment_id, wallet_id, reason))
    return True


def send_to_biller(payment: dict) -> None:
    """Call the biller outside the lock, so a slow biller does not stop other payments."""
    adapter = adapters.get(payment["biller_id"])
    if adapter is None:
        return
    with lock:
        payment["status"] = "SentToBiller"
    try:
        result = adapter.pay(payment["id"], payment["reference"], payment["amount"])
    except Exception:
        logger.exception("unexpected answer from %s", payment["biller_id"])
        result = BillerResult(BillerStatus.UNKNOWN, reason="unreadable response")
    if result.status == BillerStatus.PAID:
        finish_payment(payment, True, "biller confirmed")
    elif result.status == BillerStatus.REFUSED:
        finish_payment(payment, False, result.reason or "biller refused")
    elif result.status == BillerStatus.UNKNOWN:
        with lock:
            if payment["status"] == "SentToBiller":
                payment["status"] = "Unknown"
                record_audit(payment["wallet_id"], "payment_unknown", payment["id"], "biller timeout")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/wallets")
def create_wallet(payload: WalletCreate) -> dict:
    wallet_id = str(uuid4())
    with lock:
        wallets[wallet_id] = {"id": wallet_id, "owner_id": payload.owner_id, "verification": payload.verification}
        if payload.available:
            add_movement(wallet_id, "topup", payload.available, "initial balance")
        record_audit(payload.owner_id, "wallet_created", wallet_id, "registration")
    available, held = wallet_balances(wallet_id)
    return {"id": wallet_id, "available": available, "held": held}


@app.get("/api/wallets/{wallet_id}")
def get_wallet(wallet_id: str) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    available, held = wallet_balances(wallet_id)
    return {**wallets[wallet_id], "available": available, "held": held}


@app.get("/api/wallets/{wallet_id}/ledger")
def get_ledger(wallet_id: str) -> list[dict]:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    return ledger[wallet_id]


@app.post("/api/wallets/{wallet_id}/topup")
def topup_wallet(wallet_id: str, payload: TopUp) -> dict:
    require_wallet(wallet_id)
    with lock:
        add_movement(wallet_id, "topup", payload.amount, payload.source)
        record_audit(wallet_id, "wallet_topup", wallet_id, payload.source)
    return get_wallet(wallet_id)


# hold / capture / release / refund have no public endpoints on purpose:
# money moves only through the payment life cycle.


@app.get("/api/billers")
def list_billers() -> list[dict]:
    return list(billers.values())


@app.post("/api/billers")
def create_biller(payload: BillerCreate) -> dict:
    if payload.id in billers:
        raise HTTPException(409, "Biller already exists")
    if payload.min_amount > payload.max_amount:
        raise HTTPException(422, "min_amount must not exceed max_amount")
    record = payload.model_dump()
    billers[payload.id] = record
    record_audit("admin", "biller_created", payload.id, "admin action")
    return record


@app.get("/api/billers/{biller_id}")
def get_biller(biller_id: str) -> dict:
    if biller_id not in billers:
        raise HTTPException(404, "Biller not found")
    return billers[biller_id]


@app.put("/api/billers/{biller_id}")
def update_biller(biller_id: str, payload: BillerCreate) -> dict:
    if biller_id not in billers:
        raise HTTPException(404, "Biller not found")
    if payload.id != biller_id:
        raise HTTPException(422, "Biller id cannot be changed")
    if payload.min_amount > payload.max_amount:
        raise HTTPException(422, "min_amount must not exceed max_amount")
    billers[biller_id] = payload.model_dump()
    record_audit("admin", "biller_updated", biller_id, "admin action")
    return billers[biller_id]


@app.post("/api/billers/{biller_id}/disable")
def disable_biller(biller_id: str) -> dict:
    if b_id := biller_id:
        if b_id not in billers:
            raise HTTPException(404, "Biller not found")
        billers[b_id]["active"] = False
        record_audit("admin", "biller_disabled", b_id, "admin action")
        return billers[b_id]
    raise HTTPException(404, "Biller not found")


@app.post("/api/inquiries")
def create_inquiry(payload: InquiryRequest) -> dict:
    biller = billers.get(payload.biller_id)
    if not biller or not biller["active"]:
        raise HTTPException(404, "Biller not found or disabled")
    adapter = adapters.get(payload.biller_id)
    if adapter is not None and biller["service_type"] != "mobile":
        try:
            amount = adapter.inquire(payload.reference).amount
        except Exception as error:
            raise HTTPException(502, "Biller inquiry failed") from error
    elif biller["service_type"] == "mobile":
        amount = Decimal(100)
    elif biller["service_type"] == "internet":
        amount = Decimal(250)
    else:
        amount = Decimal(350)
    fee = fee_for(payload.biller_id, amount)
    return {
        "biller_id": payload.biller_id,
        "reference": payload.reference,
        "amount_due": money(amount),
        "fee": fee,
        "total": money(amount + fee),
    }


@app.post("/api/fees/calculate")
def calculate_fee(biller_id: str, amount: Decimal) -> dict:
    if amount <= 0:
        raise HTTPException(422, "Amount must be positive")
    fee = fee_for(biller_id, amount)
    return {"biller_id": biller_id, "amount": money(amount), "fee": fee, "total": money(amount + fee)}


@app.post("/api/payments")
def create_payment(request: Request, payload: PaymentCreate) -> dict:
    key = request.headers.get("Idempotency-Key")
    # The key belongs to one wallet, and the whole check-and-hold is atomic.
    scoped_key = f"{payload.wallet_id}:{key}" if key else None
    fingerprint = payload.model_dump()
    payment = None
    with lock:
        if scoped_key and scoped_key in idempotency:
            saved = idempotency[scoped_key]
            if saved["request"] != fingerprint:
                raise HTTPException(409, "Idempotency-Key already used for a different payment")
            return saved["result"]
        require_wallet(payload.wallet_id)
        if payload.biller_id not in billers or not billers[payload.biller_id]["active"]:
            raise HTTPException(404, "Biller not found or disabled")
        if payload.agent_id and (
            payload.agent_id not in wallets or payload.agent_id == payload.wallet_id
        ):
            raise HTTPException(422, "agent_id must be another existing wallet")
        if is_blocked(payload.wallet_id):
            raise HTTPException(403, "Account is blocked")

        now_time = now()
        recent = [t for t in payment_times[payload.wallet_id] if now_time - t <= VELOCITY_WINDOW]
        if len(recent) >= VELOCITY_MAX:
            velocity_blocks[payload.wallet_id] = now_time + BLOCK_DURATION
            payment_times[payload.wallet_id] = []
            record_audit("system", "account_blocked", payload.wallet_id, "velocity limit")
            raise HTTPException(403, "Velocity limit exceeded; account blocked for 10 minutes")
        payment_times[payload.wallet_id] = [*recent, now_time]

        available, held = wallet_balances(payload.wallet_id)
        fee = fee_for(payload.biller_id, payload.amount)
        total = money(payload.amount + fee)
        payment_id = str(uuid4())
        error = limit_error(payload.wallet_id, payload.biller_id, payload.amount)
        if error is None and total > available:
            error = "Insufficient funds"
        if error:
            result = {"payment_id": payment_id, "status": "Rejected", "message": error, "held": held}
        else:
            add_movement(payload.wallet_id, "hold", total, payment_id)
            payment = {
                "id": payment_id,
                "wallet_id": payload.wallet_id,
                "biller_id": payload.biller_id,
                "amount": payload.amount,
                "fee": fee,
                "total": total,
                "commission": calculator.commission(fee_rule(payload.biller_id), payload.amount),
                "agent_id": payload.agent_id,
                "reference": payload.reference,
                "status": "FundsHeld",
                "created_at": now_time,
            }
            payments[payment_id] = payment
            result = {
                "payment_id": payment_id,
                "status": "FundsHeld",
                "message": "Funds held",
                "held": held + total,
            }
        if scoped_key:
            idempotency[scoped_key] = {"request": fingerprint, "result": result}
        record_audit(payload.wallet_id, "payment_created", payment_id, result["message"])

    if payment is not None:
        send_to_biller(payment)
        if payment["status"] != "FundsHeld":
            with lock:
                result["status"] = payment["status"]
                result["message"] = f"Payment {payment['status']}"
                result["held"] = wallet_balances(payload.wallet_id)[1]
    return result


@app.get("/api/payments")
def list_payments() -> list[dict]:
    return list(payments.values())


@app.get("/api/payments/{payment_id}")
def get_payment(payment_id: str) -> dict:
    if payment_id not in payments:
        raise HTTPException(404, "Payment not found")
    return payments[payment_id]


@app.post("/api/payments/{payment_id}/complete")
def complete_payment(payment_id: str) -> dict:
    payment = get_payment(payment_id)
    if payment["status"] == "Completed":
        return payment
    if not finish_payment(payment, True, "biller confirmed"):
        raise HTTPException(409, "Invalid payment transition")
    return payment


@app.post("/api/payments/{payment_id}/fail")
def fail_payment(payment_id: str) -> dict:
    payment = get_payment(payment_id)
    if not finish_payment(payment, False, "biller refused"):
        raise HTTPException(409, "Invalid payment transition")
    return payment


@app.post("/api/payments/{payment_id}/unknown")
def unknown_payment(payment_id: str) -> dict:
    payment = get_payment(payment_id)
    with lock:
        if payment["status"] != "SentToBiller":
            raise HTTPException(409, "Invalid payment transition")
        payment["status"] = "Unknown"
        record_audit(payment["wallet_id"], "payment_unknown", payment_id, "biller timeout")
    return payment


@app.post("/api/payments/{payment_id}/refund")
def refund_payment(payment_id: str) -> dict:
    """Failed -> Refunded. The money already went back when the hold was released."""
    payment = get_payment(payment_id)
    with lock:
        if payment["status"] == "Refunded":
            return payment
        if payment["status"] != "Failed":
            raise HTTPException(409, "Only failed or already-refunded payments can be refunded")
        payment["status"] = "Refunded"
        record_audit(payment["wallet_id"], "payment_refunded", payment_id, "hold already released")
    return payment


@app.post("/api/callbacks/topupnet")
def topupnet_callback(payload: CallbackRequest) -> dict:
    ref = payload.payment_reference
    matches = [
        p
        for p in payments.values()
        if p["biller_id"] == "topupnet" and ref in (p["id"], p["reference"])
    ]
    if not matches:
        raise HTTPException(404, "Payment reference not found")
    open_matches = [p for p in matches if p["status"] in OPEN_STATUSES]
    if len(open_matches) > 1:
        raise HTTPException(409, "Ambiguous reference; send the payment id")
    payment = open_matches[0] if open_matches else matches[-1]
    success = payload.outcome == "success"
    reason = "TopUpNet confirmed" if success else "TopUpNet refused"
    applied = finish_payment(payment, success, reason)
    if not applied:
        record_audit(
            payment["wallet_id"],
            "duplicate_callback_ignored",
            payment["id"],
            f"callback '{payload.outcome}' ignored; already {payment['status']}",
        )
    return {"ignored": not applied, "payment_id": payment["id"], "status": payment["status"]}


@app.post("/api/fraud/check")
def fraud_check(wallet_id: str, amount: Decimal) -> dict:
    wallet = require_wallet(wallet_id)
    if amount > DAILY_LIMITS[wallet["verification"]]:
        return {"allowed": False, "reason": "Daily payment limit exceeded"}
    if amount < SINGLE_MIN or amount > SINGLE_MAX:
        return {"allowed": False, "reason": "Single payment limit exceeded"}
    if is_blocked(wallet_id):
        return {"allowed": False, "reason": "Account blocked"}
    return {"allowed": True, "reason": "Checks passed"}


@app.post("/api/accounts/{wallet_id}/block")
def block_account(wallet_id: str) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    blocked_accounts.add(wallet_id)
    record_audit("support", "account_blocked", wallet_id, "support action")
    return {"wallet_id": wallet_id, "blocked": True}


@app.post("/api/accounts/{wallet_id}/unblock")
def unblock_account(wallet_id: str) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    blocked_accounts.discard(wallet_id)
    velocity_blocks.pop(wallet_id, None)
    payment_times.pop(wallet_id, None)
    record_audit("support", "account_unblocked", wallet_id, "support action")
    return {"wallet_id": wallet_id, "blocked": False}


@app.post("/api/notifications")
def send_notification(payload: NotificationRequest) -> dict:
    require_wallet(payload.wallet_id)
    notification_id = str(uuid4())
    delivered = notifier.send(payload.wallet_id, payload.channel, payload.message)
    notifications[notification_id] = {
        "id": notification_id,
        "wallet_id": payload.wallet_id,
        "channel": payload.channel,
        "message": payload.message,
        "status": "sent" if delivered else "undelivered",
        "attempts": notifier.store[-1].attempts,
    }
    return notifications[notification_id]


@app.get("/api/notifications")
def list_notifications() -> list[dict]:
    """Everything sent, including the automatic payment messages."""
    return [asdict(item) for item in notifier.store]


@app.post("/api/reconciliation")
def reconcile(payload: ReconciliationRequest) -> dict:
    # Billers receive the payment id as their reference, so match on it.
    # (A meter or phone number repeats across payments.)
    local = [
        {"reference": p["id"], "status": p["status"], "amount": str(p["amount"])}
        for p in payments.values()
        if p["biller_id"] == payload.biller_id
    ]
    try:
        report = ReconciliationService().reconcile(payload.biller_id, payload.settlement_csv, local)
    except (ValueError, ArithmeticError) as error:
        raise HTTPException(400, f"Invalid settlement file: {error}") from error
    reconciliation_reports.append(
        {"id": str(uuid4()), "biller_id": payload.biller_id, "discrepancies": report}
    )
    return reconciliation_reports[-1]


@app.get("/api/reconciliation/reports")
def reconciliation_reports_list() -> list[dict]:
    return reconciliation_reports


@app.get("/api/audit")
def audit_log() -> list[dict]:
    return audit
