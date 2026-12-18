from collections.abc import Callable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Protocol

CENT = Decimal("0.01")

def money(x) -> Decimal:
    return Decimal(str(x)).quantize(CENT, ROUND_HALF_UP)


class FeeStrategy(Protocol):
    def fee(self, amount: Decimal) -> Decimal: ...


class FixedFee:
    def __init__(self, value): self.value = money(value)
    def fee(self, amount): return self.value


class PercentageFee:
    def __init__(self, rate, minimum):
        self.rate, self.minimum = Decimal(rate), money(minimum)
    def fee(self, amount):
        return max(money(amount * self.rate), self.minimum)


class TieredFee:
    def __init__(self, threshold, low, high):
        self.threshold, self.low, self.high = Decimal(threshold), money(low), money(high)
    def fee(self, amount):
        return self.low if amount <= self.threshold else self.high


_BUILDERS = {
    "fixed": lambda c: FixedFee(c["value"]),
    "percentage": lambda c: PercentageFee(c["rate"], c["minimum"]),
    "tiered": lambda c: TieredFee(c["threshold"], c["low"], c["high"]),
}


class FeeCalculator:
    def __init__(self, config: dict, today: Callable[[], date] = date.today):
        self._strategies = {b: _BUILDERS[c["type"]](c) for b, c in config["fees"].items()}
        self._promo = config.get("promotion")
        self._rate = Decimal(config["commission_rate"])
        self._today = today

    def _promo_active(self, biller: str) -> bool:
        p = self._promo
        if not p or p["biller"] != biller:
            return False
        return date.fromisoformat(p["start"]) <= self._today() <= date.fromisoformat(p["end"])

    def fee(self, biller: str, amount: Decimal) -> Decimal:
        if self._promo_active(biller):
            return money(0)
        return self._strategies[biller].fee(Decimal(amount))

    def commission(self, biller: str, amount: Decimal) -> Decimal:
        return money(self.fee(biller, amount) * self._rate)
