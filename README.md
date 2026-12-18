# PayLink

PayLink is a bill-payment and wallet backend (similar to Fawry or Vodafone Cash). Customers pay utility bills from a digital wallet. This repository is the year-work project for the Software Engineering course.

<<<<<<< HEAD
**Status:** Phase 2 (final system). Modules are built per `docs/module-contract.md`; the stack runs with PostgreSQL, a Redis broker and three mock billers.
=======
**Status:** Phase 2 work in progress. The repository currently includes the CI workflow, local app/PostgreSQL/RabbitMQ infrastructure, module interfaces, fee calculation, and CSV reconciliation logic. It is not yet a complete payment system: mock biller services, database migrations/persistence, broker consumers, coverage enforcement, and production deployment still need to be completed and integrated by the team.
>>>>>>> origin/main

## Tech stack

- Python 3.12 and FastAPI
- PostgreSQL 16
- Redis (message broker)
- Mock billers: ElectroCo, AquaCo, TopUpNet
- Docker and Docker Compose
- GitHub Actions (CI)
- pytest and ruff

## Run it (two commands)

Requirements: Git and Docker Desktop (running).

```bash
git clone https://github.com/sohilaAreef/paylink.git
cd paylink
docker compose up --build
```

The local stack exposes:

- App health check: http://localhost:8000/health
- Current OpenAPI docs: http://localhost:8000/docs
- RabbitMQ management UI: http://localhost:15672 (paylink / paylink_dev)

<<<<<<< HEAD
Mock billers run on ports 9001 (ElectroCo), 9002 (AquaCo) and 9003 (TopUpNet).

Stop and remove the containers with:
=======
Stop the stack with:
>>>>>>> origin/main

```bash
docker compose down
```

<<<<<<< HEAD
## Rollback

If a deployment fails its health check:

1. `docker compose down`
2. `git checkout <last-good-tag-or-commit>`
3. `docker compose up -d --build`
4. `curl http://localhost:8000/health` must return 200.

Database data lives in the `pgdata` volume and is kept by these steps.
=======
Rollback to the last known-good local image/configuration by checking out that known-good Git revision and rebuilding the stack:

```bash
git checkout <known-good-commit>
docker compose up --build --force-recreate
```

Do not run `docker compose down -v` unless you intend to delete the local PostgreSQL data volume.
>>>>>>> origin/main

## Run the tests locally (without Docker)

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell; on Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

On Windows machines where Application Control blocks `.exe` files, use `python -m pytest` and `python -m ruff` rather than calling the tools directly.

## Project structure

```
app/                 FastAPI application
mock_billers/        Mock ElectroCo, AquaCo and TopUpNet servers
tests/               Automated tests
docs/                Requirements, design, ADRs, prompt log
.github/workflows/   CI pipeline
Dockerfile           Image of the application
docker-compose.yml   Application, PostgreSQL, Redis and mock billers
```

## CI pipeline

<<<<<<< HEAD
The workflow in `.github/workflows/ci.yml` runs on every push and pull request. It installs dependencies, runs ruff (lint), runs pytest with coverage, and builds the Docker images. On `main` it also deploys the stack locally with docker compose and runs a health check.
=======
The workflow in `.github/workflows/ci.yml` runs on every push and pull request. It installs development dependencies, runs Ruff and pytest, validates the Compose configuration, and builds the application image. Coverage reporting/enforcement and deployment to a persistent local runner are not configured yet.

## Reconciliation

`app/reconciliation/service.py` compares settlement CSV rows (`reference,status,amount`) with payment records supplied by the caller and reports status, amount, missing-payment, and unmatched-settlement discrepancies. It is currently an in-memory module interface; database-backed payment lookup and an API endpoint are not implemented.

## Phase 2 architecture notes

- `docs/adr/`: proposed architecture, event communication, and data ownership decisions. The team should review and agree on these decisions.
- `docs/architecture-quality-analysis.md`: performance, availability, and modifiability trade-offs.
- `docs/deployment-comparison.md`: local Compose, VM, and managed-container deployment trade-offs.
- `docs/06-er-database.puml`: planned ER model; database migrations and tables are not implemented yet.
>>>>>>> origin/main

## Team workflow

- Do not push directly to `main`. Work on a branch and open a Pull Request.
- Another teammate reviews and approves every Pull Request before it is merged.
- The CI check `build-lint-test` must pass before merging.
- A branch ruleset named `protect-main` is configured for `main`. GitHub does not enforce rulesets on private repositories in free personal accounts, so the team applies this rule manually.

## Documentation

- `docs/requirements.md`: requirements pack
- `docs/*.puml`: design diagrams (PlantUML)
- `docs/adr/`: architecture decision records
- `docs/deployment-comparison.md`: deployment options comparison
- `docs/prompt-log.md`: log of AI prompts and verdicts
- `docs/adr/`: architecture decision records
- `docs/quality-analysis.md`: performance, availability, modifiability
- `docs/deployment-comparison.md`: local vs VM vs managed containers
- `docs/module-contract.md`: module owners and interfaces