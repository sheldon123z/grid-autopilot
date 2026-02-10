<!-- OPENSPEC:START -->

# OpenSpec Instructions

These instructions are for AI assistants working in this project.

Always open `@/openspec/AGENTS.md` when the request:

- Mentions planning or proposals (words like proposal, spec, change, plan)
- Introduces new capabilities, breaking changes, architecture shifts, or big performance/security work
- Sounds ambiguous and you need the authoritative spec before coding

Use `@/openspec/AGENTS.md` to learn:

- How to create and apply change proposals
- Spec format and conventions
- Project structure and guidelines

Keep this managed block so 'openspec update' can refresh the instructions.

<!-- OPENSPEC:END -->

Repository Guidelines

## Project Structure & Module Organization

Core services live in `services/` and are grouped by platform (`gmcp`, `isdp`, `fcds`). Each service typically follows the `main.py`, `api/`, `core/`, `models/`, `schemas/`, and `tests/` layout. Shared libraries are in `shared/` (models, agent framework, utils, schemas, proto). Operational config is split across `configs/` and `infrastructure/` (Docker, Kubernetes). Product docs are in `docs/`, specs in `specs/`, and proposal work in `openspec/changes/`. UI code is in `services/isdp/human_ai/frontend`. Data assets live in `data/`, prompts in `prompts/`, and utilities in `scripts/`.

## Build, Test, and Development Commands

- `make install` installs Python deps and pre-commit hooks.
- `make dev` starts local services via `infrastructure/docker/docker-compose.dev.yml`.
- `make lint` runs Ruff and mypy; `make format` runs Black and Ruff fixes.
- `make test` runs unit tests; `make test-integration` runs integration tests.
- `make test-cov` generates coverage reports for `services/` and `shared/`.
- `make docker-build` builds per-service images; `make k8s-deploy-dev` deploys to dev.
- Frontend: `cd services/isdp/human_ai/frontend && npm install`, then `npm run dev` or `npm run test`.

## Coding Style & Naming Conventions

Python follows PEP 8 with Black (100-char line length), Ruff, and mypy. Use type annotations and Google-style docstrings. Naming: modules/functions `snake_case`, classes `CapWords`, constants `UPPER_SNAKE_CASE`. Frontend code is TypeScript/React with ESLint and Tailwind; keep components in `PascalCase` and hooks in `useX` form.

## Testing Guidelines

Testing is primarily with `pytest`; unit tests live under `tests/unit`, integration tests under `tests/integration`, and files use `test_*.py`. Coverage target is >= 80% for new changes. Frontend tests use Vitest (`npm run test`, `npm run test:coverage`).

## Commit & Pull Request Guidelines

Commits follow Conventional Commits (`feat(scope): ...`, `fix(scope): ...`, `chore: ...`). Branches use `feature/*`, `fix/*`, `docs/*`, `refactor/*`, or `test/*`. PRs should include a clear description, link relevant issues, pass CI, and receive at least one review.

## Configuration & Security Tips

Prefer `configs/` for reusable settings and `.env` (via `python-dotenv`) for local secrets. Never commit credentials; use `make check-secrets` before shipping.
