from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import RLock
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from app.fraud.chain import (
    FraudChain,
    FraudDataProvider,
    BlockedAccountRule,
    AmountLimitRule,
    DailyLimitRule,
    VelocityRule,
)
from app.shared.types import PaymentRequest, PaymentStatus
from app.payment.state_machine import get_state
from app.payment.stub_biller import StubBillerFactory
from concurrent.futures import ThreadPoolExecutor, TimeoutError

app = FastAPI(title="PayLink", version="2.0.0")
lock = RLock()
biller_factory = StubBillerFactory()
biller_executor = ThreadPoolExecutor(max_workers=10)
BILLER_TIMEOUT_SECONDS = 12

class WalletCreate(BaseModel):
    owner_id: str
    verification: Literal["basic", "verified"] = "basic"
    available: Decimal = Decimal(0)


class TopUp(BaseModel):
    amount: Decimal = Field(gt=0)
    source: str = "card"


class HoldRequest(BaseModel):
    amount: Decimal = Field(gt=0)
    payment_id: str


class MoneyRequest(BaseModel):
    amount: Decimal = Field(gt=0)
    reason: str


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
    amount: Decimal = Field(gt=0)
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
blocked_accounts: set[str] = set()
payment_times: dict[str, list[datetime]] = defaultdict(list)
blocked_until: dict[str, datetime] = {}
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


def now() -> datetime:
    return datetime.now(UTC)

def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))

def is_account_blocked(wallet_id: str) -> bool:
    if wallet_id not in blocked_accounts:
        return False

    expiry = blocked_until.get(wallet_id)

    # Manual support blocks do not expire automatically
    if expiry is None:
        return True

    if now() >= expiry:
        blocked_accounts.discard(wallet_id)
        blocked_until.pop(wallet_id, None)
        return False

    return True


def apply_velocity_block(wallet_id: str) -> None:
    blocked_accounts.add(wallet_id)
    blocked_until[wallet_id] = now() + timedelta(minutes=10)

def build_fraud_chain() -> FraudChain:
    provider = FraudDataProvider(
        is_blocked=is_account_blocked,
        get_verification=lambda wallet_id: wallets[wallet_id]["verification"],
        get_daily_total=lambda wallet_id: sum(
            (
                payment["amount"]
                for payment in payments.values()
                if payment["wallet_id"] == wallet_id
                and payment.get("created_at")
                and payment["created_at"].date() == now().date()
                and payment["status"] not in {"Rejected", "Failed"}
            ),
            Decimal("0.00"),
        ),
        get_recent_payments=lambda wallet_id: payment_times[wallet_id],
        block_account=apply_velocity_block,
    )

    return FraudChain([
        BlockedAccountRule(provider),
        AmountLimitRule(),
        DailyLimitRule(provider),
        VelocityRule(provider, now),
    ])


fraud_chain = build_fraud_chain()

def wallet_balances(wallet_id: str) -> tuple[Decimal, Decimal]:
    available = Decimal(0)
    held = Decimal(0)
    for entry in ledger[wallet_id]:
        if entry["movement"] in {"topup", "refund"}:
            available += entry["amount"]
        elif entry["movement"] == "release":
            available += entry["amount"]
            held -= entry["amount"]
        elif entry["movement"] in {"hold"}:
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

def transition_payment(payment_id: str, new_status: PaymentStatus) -> dict:
    payment = payments.get(payment_id)

    if payment is None:
        raise ValueError("Payment not found")

    current_status = PaymentStatus(payment["status"])
    current_state = get_state(current_status)

    current_state.transition_to(new_status)

    payment["status"] = new_status.value

    return payment

def fee_for(biller_id: str, amount: Decimal) -> Decimal:
    biller = billers.get(biller_id)
    if biller is None:
        raise HTTPException(404, "Biller not found")
    service = biller["service_type"]
    if service in {"electricity", "water"}:
        return Decimal("2.50")
    if service == "mobile":
        return max(money(amount * Decimal("0.015")), Decimal("1.00"))
    if service == "internet":
        return Decimal("2.00") if amount <= Decimal(200) else Decimal("4.00")
    return Decimal(0)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/wallets")
def create_wallet(payload: WalletCreate) -> dict:
    wallet_id = str(uuid4())
    with lock:
        wallets[wallet_id] = {"id": wallet_id, "owner_id": payload.owner_id, "verification": payload.verification}
        if payload.available:
            ledger[wallet_id].append(
                {"movement": "topup", "amount": money(payload.available), "reason": "initial balance"}
            )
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
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    with lock:
        ledger[wallet_id].append(
            {"movement": "topup", "amount": money(payload.amount), "reason": payload.source}
        )
        record_audit(wallet_id, "wallet_topup", wallet_id, payload.source)
    return get_wallet(wallet_id)


@app.post("/api/wallets/{wallet_id}/hold")
def hold_wallet(wallet_id: str, payload: HoldRequest) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    available, _ = wallet_balances(wallet_id)
    if payload.amount > available:
        raise HTTPException(409, "Insufficient available funds")
    with lock:
        ledger[wallet_id].append(
            {"movement": "hold", "amount": money(payload.amount), "reason": payload.payment_id}
        )
        record_audit(wallet_id, "funds_held", wallet_id, payload.payment_id)
    return get_wallet(wallet_id)


@app.post("/api/wallets/{wallet_id}/release")
def release_wallet(wallet_id: str, payload: MoneyRequest) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    with lock:
        ledger[wallet_id].append(
            {"movement": "release", "amount": money(payload.amount), "reason": payload.reason}
        )
        record_audit(wallet_id, "funds_released", wallet_id, payload.reason)
    return get_wallet(wallet_id)


@app.post("/api/wallets/{wallet_id}/capture")
def capture_wallet(wallet_id: str, payload: MoneyRequest) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    with lock:
        ledger[wallet_id].append(
            {"movement": "capture", "amount": money(payload.amount), "reason": payload.reason}
        )
        record_audit(wallet_id, "funds_captured", wallet_id, payload.reason)
    return get_wallet(wallet_id)


@app.post("/api/wallets/{wallet_id}/refund")
def refund_wallet(wallet_id: str, payload: MoneyRequest) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    with lock:
        ledger[wallet_id].append(
            {"movement": "refund", "amount": money(payload.amount), "reason": payload.reason}
        )
        record_audit(wallet_id, "refund", wallet_id, payload.reason)
    return get_wallet(wallet_id)


@app.get("/api/billers")
def list_billers() -> list[dict]:
    return list(billers.values())


@app.post("/api/billers")
def create_biller(payload: BillerCreate) -> dict:
    if payload.id in billers:
        raise HTTPException(409, "Biller already exists")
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
    if b_id := biller_id:
        billers[b_id] = payload.model_dump()
        record_audit("admin", "biller_updated", b_id, "admin action")
        return billers[b_id]
    raise HTTPException(404, "Biller not found")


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
    if biller["service_type"] == "mobile":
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
    fee = fee_for(biller_id, amount)
    return {"biller_id": biller_id, "amount": money(amount), "fee": fee, "total": money(amount + fee)}


@app.post("/api/payments")
def create_payment(request: Request, payload: PaymentCreate) -> dict:
    key = request.headers.get("Idempotency-Key")
    if key and key in idempotency:
        return idempotency[key]
    if payload.wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    if payload.biller_id not in billers or not billers[payload.biller_id]["active"]:
        raise HTTPException(404, "Biller not found or disabled")
    if is_account_blocked(payload.wallet_id):
        raise HTTPException(403, "Account is blocked")

    now_time = now()
    recent = [t for t in payment_times[payload.wallet_id] if (now_time - t).total_seconds() <= 60]
    if len(recent) >= 5:
       apply_velocity_block(payload.wallet_id)
       raise HTTPException(403, "Velocity limit exceeded; account blocked for 10 minutes")
    recent.append(now_time)
    payment_times[payload.wallet_id] = recent

    available, held = wallet_balances(payload.wallet_id)
    fee = fee_for(payload.biller_id, payload.amount)
    total = money(payload.amount + fee)
    if total > available:
        result = {
            "payment_id": str(uuid4()),
            "status": "Rejected",
            "message": "Insufficient funds",
            "held": held,
        }
    else:
        payment_id = str(uuid4())
        payments[payment_id] = {
            "id": payment_id,
            "wallet_id": payload.wallet_id,
            "biller_id": payload.biller_id,
            "amount": payload.amount,
            "fee": fee,
            "total": total,
            "reference": payload.reference,
            "agent_id": payload.agent_id,
            "created_at": now_time,
            "status": PaymentStatus.INITIATED.value,
        }
        with lock:
            ledger[payload.wallet_id].append(
                {"movement": "hold", "amount": total, "reason": payment_id}
            )
            transition_payment(
            payment_id,
            PaymentStatus.FUNDS_HELD)
        result = {
            "payment_id": payment_id,
            "status": "FundsHeld",
            "message": "Funds held",
            "held": held + total,
        }
        try:
            with lock:
                transition_payment(
                    payment_id,
                    PaymentStatus.SENT_TO_BILLER,
                )

            biller_request = PaymentRequest(
                idempotency_key=key or payment_id,
                wallet_id=payload.wallet_id,
                biller_id=payload.biller_id,
                amount=payload.amount,
                inputs={"reference": payload.reference},
                agent_id=payload.agent_id,
            )

            adapter = biller_factory.get(payload.biller_id)

            response = biller_executor.submit(
                adapter.pay,
                biller_request,
            ).result(timeout=BILLER_TIMEOUT_SECONDS)

            if response.status == "paid":
                complete_payment(payment_id)
                result["status"] = "Completed"
                result["message"] = "Payment completed"

            elif response.status == "refused":
                fail_payment(payment_id)
                result["status"] = "Failed"
                result["message"] = "Biller refused payment"

            else:
                result["status"] = "SentToBiller"
                result["message"] = "Waiting for biller confirmation"

        except TimeoutError:
            unknown_payment(payment_id)
            result["status"] = "Unknown"
            result["message"] = "Biller response timed out"

        except Exception:
            fail_payment(payment_id)
            result["status"] = "Failed"
            result["message"] = "Payment failed"

    if key:
        idempotency[key] = result
    record_audit(payload.wallet_id, "payment_created", result["payment_id"], result["message"])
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
    payment = payments.get(payment_id)
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment["status"] == "Completed":
        return payment
    if payment["status"] not in {"FundsHeld", "SentToBiller", "Unknown"}:
        raise HTTPException(409, "Invalid payment transition")
    with lock:
        if payment["status"] == "FundsHeld":
           transition_payment(payment_id, PaymentStatus.SENT_TO_BILLER)
        transition_payment(payment_id, PaymentStatus.COMPLETED)
        ledger[payment["wallet_id"]].append(
            {"movement": "capture", "amount": payment["total"], "reason": payment_id}
        )
        payment["status"] = "Completed"
    record_audit(payment["wallet_id"], "payment_completed", payment_id, "biller confirmed")
    return payment


@app.post("/api/payments/{payment_id}/fail")
def fail_payment(payment_id: str) -> dict:
    payment = payments.get(payment_id)
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment["status"] not in {"FundsHeld", "SentToBiller", "Unknown"}:
        raise HTTPException(409, "Invalid payment transition")
    with lock:
        if payment["status"] == "FundsHeld":
         transition_payment(payment_id, PaymentStatus.SENT_TO_BILLER)
        ledger[payment["wallet_id"]].append(
            {"movement": "release", "amount": payment["total"], "reason": payment_id}
        )
        transition_payment(payment_id, PaymentStatus.FAILED)
        payment["status"] = "Failed"
    record_audit(payment["wallet_id"], "payment_failed", payment_id, "biller refused")
    return payment


@app.post("/api/payments/{payment_id}/unknown")
def unknown_payment(payment_id: str) -> dict:
    payment = payments.get(payment_id)
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment["status"] != "SentToBiller":
        raise HTTPException(409, "Invalid payment transition")
    transition_payment(payment_id, PaymentStatus.UNKNOWN)
    payment["status"] = "Unknown"
    record_audit(payment["wallet_id"], "payment_unknown", payment_id, "biller timeout")
    return payment


@app.post("/api/payments/{payment_id}/refund")
def refund_payment(payment_id: str) -> dict:
    payment = payments.get(payment_id)
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment["status"] not in {"Failed", "Refunded"}:
        raise HTTPException(409, "Only failed or already-refunded payments can be refunded")
    if payment["status"] == "Refunded":
        return payment
    refund_wallet(
        payment["wallet_id"],
        MoneyRequest(amount=payment["total"], reason=f"refund:{payment_id}"),
    )
    payment["status"] = "Refunded"
    record_audit(payment["wallet_id"], "payment_refunded", payment_id, "refund completed")
    return payment


@app.post("/api/callbacks/topupnet")
def topupnet_callback(payload: CallbackRequest) -> dict:
    for payment in payments.values():
        if payment["reference"] == payload.payment_reference:
            if payment["status"] in {"Completed", "Failed", "Refunded"}:
                return {"ignored": True, "payment_id": payment["id"], "status": payment["status"]}
            if payload.outcome == "success":
                complete_payment(payment["id"])
            else:
                with lock:
                    if payment["status"] == "FundsHeld":
                       transition_payment(payment["id"], PaymentStatus.SENT_TO_BILLER)
                    ledger[payment["wallet_id"]].append(
                        {"movement": "release", "amount": payment["total"], "reason": payment["id"]}
                    )
                    transition_payment(payment["id"], PaymentStatus.FAILED)
                    payment["status"] = "Failed"
                record_audit(payment["wallet_id"], "payment_failed", payment["id"], "TopUpNet refused")
            return {"ignored": False, "payment_id": payment["id"], "status": payment["status"]}
    raise HTTPException(404, "Payment reference not found")


@app.post("/api/fraud/check")
def fraud_check(wallet_id: str, amount: Decimal) -> dict:
    if wallet_id not in wallets:
        raise HTTPException(404, "Wallet not found")
    wallet = wallets[wallet_id]
    daily_limit = Decimal(30000) if wallet["verification"] == "verified" else Decimal(5000)
    if amount > daily_limit:
        return {"allowed": False, "reason": "Daily payment limit exceeded"}
    if amount < Decimal(5) or amount > Decimal(10000):
        return {"allowed": False, "reason": "Single payment limit exceeded"}
    if is_account_blocked(wallet_id):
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
    blocked_until.pop(wallet_id, None)
    record_audit("support", "account_unblocked", wallet_id, "support action")
    return {"wallet_id": wallet_id, "blocked": False}


@app.post("/api/notifications")
def send_notification(payload: NotificationRequest) -> dict:
    notification_id = str(uuid4())
    notifications[notification_id] = {
        "id": notification_id,
        "wallet_id": payload.wallet_id,
        "channel": payload.channel,
        "message": payload.message,
        "status": "sent",
        "attempts": 1,
    }
    return notifications[notification_id]


@app.get("/api/notifications")
def list_notifications() -> list[dict]:
    return list(notifications.values())


@app.post("/api/reconciliation")
def reconcile(payload: ReconciliationRequest) -> dict:
    local = [
        {
            "reference": payment["reference"],
            "status": payment["status"],
            "amount": str(payment["amount"]),
        }
        for payment in payments.values()
        if payment["biller_id"] == payload.biller_id
    ]
    from app.reconciliation.service import ReconciliationService

    report = ReconciliationService().reconcile(payload.biller_id, payload.settlement_csv, local)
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
