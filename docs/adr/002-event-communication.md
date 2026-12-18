# ADR 002: Broker-backed events for notifications and reconciliation

- **Status:** Proposed
- **Context:** Payment completion and failure must not depend on notification-provider availability. Reconciliation also needs to consume payment outcomes without making payment processing wait for the report.

## Options

1. **Synchronous module calls:** payment processing calls notification and reconciliation code directly.
2. **In-process event bus:** modules publish domain events to subscribers inside the application.
3. **Message broker:** publish domain events to a broker consumed by notification and reconciliation workers.

## Decision

Publish `PaymentCompleted` and `PaymentFailed` events from payment processing. Evolve notifications and reconciliation to consume those events through RabbitMQ, with consumers designed to tolerate duplicate delivery. Keep event payloads in `app/shared/events.py` and service-specific consumers in their owning packages.

## Consequences

- Payment processing is decoupled from downstream availability and can acknowledge work before notifications are delivered.
- Consumers must be idempotent, messages need retry/dead-letter handling, and local development has an additional broker dependency.
- The repository currently defines the event data types only; broker publishing, consumers, and durable retry behavior remain implementation work.
