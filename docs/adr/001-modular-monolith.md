# ADR 001: Modular monolith for the PayLink application

- **Status:** Proposed
- **Context:** PayLink needs independently owned modules, while the team must build and run the complete system locally in a short project.

## Options

1. **Modular monolith:** one deployable application with explicit packages and module interfaces.
2. **Microservices:** deploy every business module as a separate service.

## Decision

Use a modular monolith for the core payment, wallet, catalog, fee, fraud, and integration modules. Keep package boundaries and public interfaces explicit. Run infrastructure dependencies and mock billers as separate Compose services.

## Consequences

- The team can build and test the core flow with one application deployment and fewer operational dependencies.
- Module boundaries make later service extraction possible, but the monolith requires discipline to avoid cross-module data access.
- A single application deployment is simpler but does not provide independent scaling or failure isolation between core modules.

## Revisit when

Operational or scaling measurements show that a module needs independent deployment, or module ownership causes sustained coordination bottlenecks.
