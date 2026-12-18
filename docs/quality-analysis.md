# Quality analysis: performance, availability, modifiability

Choice: modular monolith plus event-driven Notifications and Reconciliation (ADR 0001, 0002).

## Performance (target: 100 payments/second for 1 minute)
- The money path is one process and one database transaction, with no network hop between wallet and payment.
- The slowest step is the biller call (AquaCo 2 to 4 s, timeout 10 s). It must not hold a database lock: hold the funds, commit, then call the biller, then capture in a second transaction.
- Biller calls should run concurrently (async), or throughput is limited by the slowest biller.
- Notifications run off the request path through the broker.
- Evidence to add: load test results against the mock billers (fill in the measured number).

## Availability
- A biller outage affects only payments to that biller (separate adapters and timeouts). Other billers keep working.
- A timeout makes the payment `Unknown` and the funds stay held; retries after 1, 5 and 15 minutes, then reconciliation decides. No automatic refund.
- If the broker is down, payments still complete; notifications are recovered later from the database.
- Weak point: the single application process and the single database are single points of failure. Mitigation: restart policy in compose and database backups; real redundancy only in the cloud options (see deployment comparison).

## Modifiability
- Adding a biller: a new adapter plus configuration (hard case 8). Payment, Wallet and Fees do not change.
- ElectroCo v2: only the ElectroCo integration folder changes (field names, piasters, signature). Proven by `git diff --stat`.
- Fee and limit values are in configuration, not in code.
- Risk: modules share one codebase, so boundaries are kept by convention and review, not by the network.
