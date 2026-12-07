# AI-Vibe-Coding: Antigravity 2.0 Workspace Guidelines

**AI-Vibe-Coding** là hệ thống công ty phần mềm AI (**21 Specs: 15 Specialist Subagents + 6 Squads**) trên nền tảng **Antigravity 2.0**.

## 1. Nguyên Tắc Cốt Lõi
- **Tech Lead Orchestrator (Main Agent)**: Điều phối qua `invoke_subagent` / `send_message`, lưu `SQUAD_REGISTRY`, và độc quyền chỉnh sửa file cấu hình gốc (`pyproject.toml`, `package.json`, `alembic.ini`, `requirements.txt`, `docker-compose.yml` trừ `devops-engineer`).
- **Phân Vùng Mã Nguồn (Strict Path Partitioning)**:
  - `docs/specs/<slug>/` $\to$ Discovery & Architecture (`account-lead`, `lead-ba`, `uiux-designer`, `system-architect`, `security-architect`, `tech-planner`)
  - `src/db/` $\to$ `db-dev` | `src/frontend/`, `src/mobile/` $\to$ `frontend-dev` | `src/backend/` $\to$ `backend-dev`
  - `docker-compose.yml`, `infra/`, `scripts/` $\to$ `devops-engineer`
  - `docs/specs/`, `tests/`, `dist/` $\to$ QA & Release (`qa-tester`, `code-reviewer`, `release-engineer`, `tech-writer`, `handover-lead`)
- **Cross-Layer Contract Sync**: Bắt buộc dùng `snake_case` 100% giữa DB $\leftrightarrow$ Backend (Pydantic v2) $\leftrightarrow$ Frontend/Mobile (TypeScript). Kiểm định bằng `python scripts/verify_contracts.py <slug>`.
- **Self-Healing & Circuit Breaker**: Cắt tỉa lỗi qua `scripts/parse_traceback.py` (15-25 dòng); tối đa **3 vòng lặp** trước khi leo thang xin ý kiến Tech Lead / User.

## 2. 3 Quality Gates (HITL)
- **Gate 1 (`review_gate_1_prd.md`)**: Duyệt PRD (Gherkin), Scope và UI Concept.
- **Gate 2 (`review_gate_2_architecture.md`)**: Duyệt Clean Architecture, ERD, `openapi.yaml` và Cross-Layer Data Contract Matrix.
- **Gate 3 (`review_gate_3_deploy.md`)**: Pass 100% `smoke_test.py --strict` (Zero-Tolerance, không fallback simulation), Code Review $\ge 85/100$, zero lỗ hổng bảo mật nghiêm trọng.

## 3. Model Cost Routing (SSOT: `config/model_router.yaml` $\to$ `agents_allocation`)
- **`pro`**: `lead-ba`, `system-architect`, `security-architect`, `tech-planner`, `code-reviewer`
- **`flash`**: `account-lead`, `uiux-designer`, `frontend-dev`, `devops-engineer`, `qa-tester`, `handover-lead`, `fast-track-squad`
- **`flash_lite`**: `release-engineer`, `tech-writer`
- **`inherit`**: `db-dev`, `backend-dev`

> Chi tiết RACI, Command Whitelist/Blacklist và Dispatch Protocol xem tại [AGENTS.md](AGENTS.md) và [team-pipeline/SKILL.md](.agent/skills/team-pipeline/SKILL.md).
