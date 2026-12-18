# Module contract (agreed names)

| Package | Owner | Public interface |
|---|---|---|
| app/wallet | A | WalletService |
| app/payment | A | PaymentService |
| app/fraud | A | FraudRule (chain) |
| app/integration | B | BillerAdapter, BillerAdapterFactory |
| app/fees | B | FeeStrategy, CommissionCalculator |
| app/catalog | B | BillerCatalog |
| app/notifications | B | NotificationService |
| app/reconciliation | C | ReconciliationService |
| app/shared | all | types.py, events.py |

Events: `PaymentCompleted`, `PaymentFailed`.
Money = `Decimal` always. Use the same table names as the ER diagram in docs/design.
