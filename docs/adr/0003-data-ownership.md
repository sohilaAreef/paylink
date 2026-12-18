# ADR 0003: Who owns which data

Status: Accepted

## Context
Money must never be corrupted by two modules writing the same tables.

## Options
1. **One PostgreSQL database, each table owned by exactly one module.**
2. **One database per module.**

## Decision
Option 1. Only the owning module writes its tables. Other modules use its interface.

| Module | Owns |
|---|---|
| Accounts and Wallet | users, wallets, ledger_entries, holds |
| Biller Catalog | billers, biller_services |
| Payment Processing | payments, payment_status_history |
| Notifications | notifications |
| Reconciliation | settlement_files, settlement_records |
| Shared | audit_log (append-only, written by all through one audit function) |

(Use the exact names from the ER diagram in docs/ if they differ.)

## Consequences
- Good: ACID transactions across wallet and payment; simple migrations in one place.
- Bad: modules share a database server, so a heavy query in one can slow others.
- Rejected option 2: needs distributed transactions for hold and capture.
