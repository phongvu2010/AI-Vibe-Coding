# `scripts/` Architecture & Logical Grouping

To keep the primary **Antigravity 2.0 Native SDLC** surface clean and focused, `scripts/` is separated into root-level deterministic guards/utilities and the `scripts/headless/` package:

## 1. Core Deterministic Guards (`scripts/` root)
Used directly by Native Subagents, `.agent/hooks.json`, and Quality Gates:
- `smoke_test.py` — 5-layer automated verification suite (`--offline` for sandbox, `--strict` mandatory at Gate 3 / Production).
- `verify_contracts.py` — Cross-layer AST & `snake_case` contract sync (`plan.md` ↔ DB ↔ Backend ↔ Web/Mobile).
- `verify_ownership.py` — File ownership partitioning & secret scanning (`--hook-guard`, `--agent <id>`).
- `verify_migrations.py` — Alembic migration DAG & syntax integrity check.
- `verify_network.py` — Multi-port connectivity check (Web, Backend, DB).
- `parse_traceback.py` — Compresses pytest/build tracebacks to 15–25 lines for Self-Healing loops.
- `register_agents.py` — Validates `.agent/agents/*.md` frontmatter against `config/model_router.yaml` SSOT.

## 2. Gate, Workspace & Release Utilities (`scripts/` root)
- `generate_gate_review.py` — Interactive & CLI Quality Gate review generator (enforces `smoke_test.py --strict` before Gate 3 `APPROVED`).
- `bundle_release.py` — Release ZIP & SHA-256 manifest builder (runs `smoke_test.py --strict` by default).
- `setup_frontend.py` — Switch Web client preset (`vite` / `nextjs`) or add `mobile` Expo.
- `checkpoint.py`, `snapshot.py`, `sync_state.py` — State & rollback management.
- `generate_offline_migration.py`, `generate_openapi.py`, `clean_skeleton.py`, `fix_venv.py`, `doctor.py`, `start_dev.py`.

## 3. Headless Orchestrator & App Factory (`scripts/headless/`)
Isolated secondary plane for standalone/headless CI-CD execution and `workspaces/output_project/` generation (per `ADR-001`):
- `runner.py`, `run_headless_sdlc.py`, `run_interactive_sdlc.py`, `fast_track.py`
- `agent_factory.py`, `agent_dispatcher.py`, `model_router.py`, `dag_engine.py`
- `synthesis_engine.py`, `domain_analyzer.py`, `hitl.py`, `auto_healing.py`, `auto_heal_heuristics.py`
- `persistence.py`, `state.py`, `schemas.py`, `release_bundler.py`
- `synthesis/`, `workflows/`, `core/`
