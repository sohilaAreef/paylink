# ADR 0001: Architecture style

Status: Accepted

## Context
PayLink handles money, so a payment must change the wallet and the payment record consistently. The team has three people and one day of build time. Phase 1 chose a modular monolith.

## Options
1. **Modular monolith** (one deployable, strict module boundaries).
2. **Microservices** (one service per module).

## Decision
Modular monolith, with Notifications and Reconciliation evolved to event-driven consumers through a broker.

## Consequences
- Good: a payment can hold funds, call the biller and capture in one database transaction; no distributed transactions. Simple to run with `docker compose up`. Fast to build.
- Good: modules only talk through the interfaces in `docs/module-contract.md`, so a module can be split out later.
- Bad: one deployable, so the whole app scales together and a crash affects all modules.
- Rejected option 2: network calls between wallet and payment would need sagas to keep money consistent. That is too much risk and work for the time available.
