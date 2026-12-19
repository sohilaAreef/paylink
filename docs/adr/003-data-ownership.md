# ADR 003: Module-owned data and relational persistence

- **Status:** Proposed
- **Context:** PayLink requires auditable money movements and a relational schema with at least ten tables. Cross-module writes would make payment correctness and future extraction harder to reason about.

## Options

1. **Shared tables with unrestricted access:** every module reads and writes any table.
2. **Module-owned tables in one relational database:** modules own their tables and expose operations through interfaces; other modules do not write them directly.
3. **Separate database per service:** each module owns an independent database.

## Decision

Use PostgreSQL for local deployment, with module ownership boundaries even while the application is a modular monolith. Wallet owns wallet and ledger data; payment processing owns payments and idempotency; catalog owns billers and services; notifications and reconciliation own delivery and settlement records. Cross-module changes use module interfaces or events, not direct writes.

## Consequences

- PostgreSQL transactions can protect ledger and payment invariants while the modules are deployed together.
- Ownership limits coupling, but the team must coordinate schema migrations and avoid bypassing module interfaces.
- The current repository has an ER diagram and a PostgreSQL Compose service, but no migrations or implemented persistence yet.
