# Design patterns: billers, fees, notifications

## 1. Adapter (billers)
**Problem.** Each biller has a different protocol (JSON, SOAP-style XML, async callback). Payment logic must not know them.
**Before.** `app/main.py` had no biller call at all. Payments stopped at `FundsHeld` and were completed by hand with `/complete` and `/fail`.
**AI refactoring prompt.** No separate refactoring prompt was written for this pattern; it was produced inside a larger prompt for the whole module.
**AI answer.** One adapter class per biller with `inquire()` and `pay()` returning a common `BillerResult` (`PAID`, `REFUSED`, `PENDING`, `UNKNOWN`).
**Critique.** The first answer guessed endpoints and field names. They did not match the team's mock servers, so it was rewritten against the real contracts. Timeouts and transport errors map to `UNKNOWN`, never `REFUSED`, because the brief forbids refunding an Unknown payment automatically. `TopUpNet.inquire()` raises `NotImplementedError` because that biller has no inquiry.
**Final code.** `app/billers/base.py`, `app/billers/*/adapter.py`

## 2. Factory (billers)
**Problem.** Adding a biller must not change existing code (hard case 8).
**Before.** Not present.
**AI refactoring prompt.** No separate refactoring prompt was written for this pattern; it was produced inside a larger prompt for the whole module.
**AI answer.** A registry filled by a `@register("code")` decorator and `create_adapter(code, settings)`.
**Critique.** `app/billers/__init__.py` imports every adapter module automatically, so a new biller is one new folder plus a config entry. This is covered by `test_new_biller_needs_only_registration_and_config`. Note: the module contract names `BillerAdapterFactory` in `app/integration`. Our registry lives in `app/billers`, so the names must be aligned.
**Final code.** `app/billers/factory.py`, `app/billers/__init__.py`

## 3. Strategy (fees)
**Problem.** Fee rules differ per biller (fixed, percentage with minimum, tiered) plus a promotion, and must come from configuration.
**Before.** `fee_for()` in `app/main.py` was an `if` chain with numbers written in the code, and no promotion.
**AI refactoring prompt.** No separate refactoring prompt was written for this pattern; it was produced inside a larger prompt for the whole module.
**AI answer.** `FixedFee`, `PercentageFee`, `TieredFee` behind one `fee(amount)` method, a calculator that checks the promotion window, and `commission = 40% of the fee`.
**Critique.** All money is `Decimal` with `ROUND_HALF_UP`. Promotion boundaries are inclusive and tested. Tiered rule: exactly 200 EGP costs 2.00. The promotion is `None` in the default config so no test depends on today's date. <state here whether `main.py` now calls the calculator; if not, say it is still pending>
**Final code.** `app/fees/calculator.py`, `app/fees/config.py`

## 4. Observer (notifications)
**Problem.** Notifications must react to payment results without the payment code knowing about SMS, and a provider outage must not break a payment.
**Before.** `POST /api/notifications` in `app/main.py` just stored `"status": "sent", "attempts": 1`.
**AI refactoring prompt.** No separate refactoring prompt was written for this pattern; it was produced inside a larger prompt for the whole module.
**AI answer.** A service subscribing to `PaymentCompleted` and `PaymentFailed`, retrying each channel 3 times, then marking `UNDELIVERED`.
**Critique.** The first version defined its own event bus and method signature. It was rewritten to implement the existing `NotificationService` contract and the shared `EventBus` protocol. One broad `except Exception` is deliberate (any provider error must trigger a retry). The event only carries `wallet_id`, so the message uses it as the recipient. <state here whether `subscribe_to(bus)` is called at startup; if not, say it waits for PaymentService>
**Final code.** `app/notifications/service.py`, `app/shared/events.py`

## Pattern to folder map
| Pattern | Folders and files | Tests |
|---|---|---|
| Adapter | `app/billers/base.py`, `app/billers/electroco/`, `app/billers/aquaco/`, `app/billers/topupnet/` | `tests/billers/test_adapters.py` |
| Factory | `app/billers/factory.py`, `app/billers/__init__.py` | `tests/billers/test_adapters.py` |
| Strategy | `app/fees/calculator.py`, `app/fees/config.py` | `tests/fees/test_fees.py` |
| Observer | `app/notifications/service.py`, `app/shared/events.py` | `tests/notifications/test_notifications.py` |
