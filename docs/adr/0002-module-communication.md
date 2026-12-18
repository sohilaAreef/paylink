# ADR 0002: How modules communicate

Status: Accepted

## Context
Payment processing must be strongly consistent (money). Notifications and reconciliation can happen after the payment and must not slow or break it (hard case 5: SMS down).

## Options
1. **All synchronous in-process calls.**
2. **Synchronous calls for the money path, events through a broker for Notifications and Reconciliation.**
3. Everything through events.

## Decision
Option 2. Wallet, Payment, Fraud, Fees and Biller Integration call each other through interfaces. Payment publishes `PaymentCompleted` and `PaymentFailed` to a Redis broker. Notifications and Reconciliation subscribe.

## Broker choice
Redis (already light, one container) over RabbitMQ (richer routing, heavier to run). Our needs are simple publish/subscribe with retry done in the consumer.

## Consequences
- Good: a slow or failed SMS never blocks or fails a payment.
- Good: new consumers can be added without touching Payment.
- Bad: eventual consistency for notifications; messages can be duplicated, so consumers must be idempotent.
- Bad: Redis pub/sub does not persist messages; if the consumer is down they are lost. Mitigation: reconciliation and the notification retry job recover from the database.
- Rejected option 3: making the money path event-driven adds failure modes with no benefit here.
