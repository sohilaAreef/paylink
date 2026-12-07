# PayLink

PayLink is a bill-payment and wallet backend (similar to Fawry or Vodafone Cash). Customers pay utility bills from a digital wallet. This repository is the year-work project for the Software Engineering course.

**Status:** Phase 1 (requirements, design and DevOps foundation). The application is currently a skeleton with a health endpoint; business modules are built in Phase 2.

## Tech stack

- Python 3.12 and FastAPI
- PostgreSQL 16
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

Then open:

- Health check: http://localhost:8000/health (returns `{"status":"ok"}`)
- API documentation (OpenAPI): http://localhost:8000/docs

Stop and remove the containers with:

```bash
docker compose down
```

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
tests/               Automated tests
docs/                Requirements, design, prompt log
.github/workflows/   CI pipeline (build, lint, test, Docker image)
Dockerfile           Image of the application
docker-compose.yml   Application and PostgreSQL
```

## CI pipeline

The workflow in `.github/workflows/ci.yml` runs on every push and pull request. It installs dependencies, runs ruff (lint), runs pytest, and builds the Docker image.

## Team workflow

- Do not push directly to `main`. Work on a branch and open a Pull Request.
- Another teammate reviews and approves every Pull Request before it is merged.
- The CI check `build-lint-test` must pass before merging.
- A branch ruleset named `protect-main` is configured for `main`. GitHub does not enforce rulesets on private repositories in free personal accounts, so the team applies this rule manually.

## Documentation

- `docs/requirements.md`: requirements pack
- `docs/design/`: design diagrams (Mermaid / PlantUML)
- `docs/prompt-log.md`: log of AI prompts and verdicts
