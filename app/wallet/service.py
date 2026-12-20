from threading import RLock
from abc import ABC, abstractmethod
from decimal import Decimal


class WalletService(ABC):
    """Owner: A. Balance = sum of ledger entries (never overwrite)."""

    @abstractmethod
    def hold(self, wallet_id: str, amount: Decimal, payment_id: str) -> None: ...

    @abstractmethod
    def capture(self, payment_id: str) -> None: ...

    @abstractmethod
    def release(self, payment_id: str) -> None: ...

    @abstractmethod
    def credit(self, wallet_id: str, amount: Decimal, reason: str) -> None: ...

    @abstractmethod
    def top_up(self, wallet_id: str, amount: Decimal) -> None: ...

    @abstractmethod
    def get_balance(self, wallet_id: str) -> tuple[Decimal, Decimal]:
        """Returns (available, held)."""
        
class InMemoryWalletService(WalletService):
    """Temporary in-memory implementation based on ledger entries."""

    def __init__(self):
        self.ledger = []
        self.payment_holds = {}
        self._lock = RLock()

    def _add_entry(self, wallet_id, movement, amount, reason=None, payment_id=None):
        self.ledger.append({
            "wallet_id": wallet_id,
            "movement": movement,
            "amount": amount,
            "reason": reason,
            "payment_id": payment_id,
        })

    def _validate_amount(self, amount):
        if not isinstance(amount, Decimal):
            raise TypeError("Amount must be a Decimal.")
        if not amount.is_finite() or amount <= Decimal("0.00"):
            raise ValueError("Amount must be greater than zero.")

    def get_balance(self, wallet_id: str) -> tuple[Decimal, Decimal]:
       with self._lock:
        available = Decimal("0.00")
        held = Decimal("0.00")

        for entry in self.ledger:
            if entry["wallet_id"] != wallet_id:
                continue

            amount = entry["amount"]
            movement = entry["movement"]

            if movement in ("top_up", "credit"):
                available += amount
            elif movement == "hold":
                available -= amount
                held += amount
            elif movement == "release":
                available += amount
                held -= amount
            elif movement == "capture":
                held -= amount

        return available, held
    def top_up(self, wallet_id: str, amount: Decimal) -> None:
       with self._lock:
        self._validate_amount(amount)
        self._add_entry(wallet_id, "top_up", amount)


    def credit(self, wallet_id: str, amount: Decimal, reason: str) -> None:
       with self._lock:
        self._validate_amount(amount)
        self._add_entry(wallet_id, "credit", amount, reason)

    def hold(self, wallet_id: str, amount: Decimal, payment_id: str) -> None:
      with self._lock:
        self._validate_amount(amount)

        if payment_id in self.payment_holds:
            raise ValueError("Payment already has a hold.")

        available, _ = self.get_balance(wallet_id)

        if available < amount:
            raise ValueError("Insufficient available balance.")

        self._add_entry(wallet_id, "hold", amount, payment_id=payment_id)
        self.payment_holds[payment_id] = {
            "wallet_id": wallet_id,
            "amount": amount,
            "status": "held",
        }

    def capture(self, payment_id: str) -> None:
       with self._lock:
        hold = self.payment_holds.get(payment_id)

        if hold is None or hold["status"] != "held":
            raise ValueError("No active hold found for this payment.")

        self._add_entry(
            hold["wallet_id"], "capture", hold["amount"],
            payment_id=payment_id
        )
        hold["status"] = "captured"

 
    def release(self, payment_id: str) -> None:
       with self._lock:
        hold = self.payment_holds.get(payment_id)

        if hold is None or hold["status"] != "held":
            raise ValueError("No active hold found for this payment.")

        self._add_entry(
            hold["wallet_id"], "release", hold["amount"],
            payment_id=payment_id
        )
        hold["status"] = "released"