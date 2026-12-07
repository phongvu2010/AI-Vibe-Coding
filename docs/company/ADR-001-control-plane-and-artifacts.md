# ADR-001: Primary Control Plane & Canonical Artifact Path

- **Status**: ACCEPTED (Updated for Lean Antigravity Remote Agents)
- **Scope**: Toàn bộ hệ sinh thái `AI-Vibe-Coding` (Antigravity 2.0)

---

## 1. Bối Cảnh (Context)

Hệ thống `AI-Vibe-Coding` được thiết kế tối ưu cho **Antigravity 2.0 Remote Agents / Native Orchestration**, nơi nền tảng Antigravity chịu trách nhiệm điều phối subagents (`invoke_subagent`, `send_message`, `manage_subagents`), phân bổ model và quản lý workspace.

Việc duy trì song song một Python headless orchestrator (`scripts/headless/`) và chế độ sinh app tách biệt (`workspaces/output_project/`) gây phình codebase (~12,000 dòng thừa) và làm nhiễu ngữ cảnh tìm kiếm của Remote Agents.

---

## 2. Quyết Định Kiến Trúc (Decision)

### 2.1. Primary Control Plane (Single Plane)
- **Antigravity 2.0 Native & Remote Orchestration**: Toàn bộ điều phối qua [AGENTS.md](../../AGENTS.md), `.agent/agents/*.md`, `.agent/skills/team-pipeline/SKILL.md`, và `config/model_router.yaml -> agents_allocation`.
- **In-Place Development (`src/`)**: Mọi mã nguồn phát triển trực tiếp trên `src/db/`, `src/backend/`, `src/frontend/`, `src/mobile/`.
- **Deterministic Guardrails (`scripts/`)**: Giữ lại bộ script kiểm định tất định (`verify_ownership.py`, `verify_contracts.py`, `verify_migrations.py`, `smoke_test.py`, `parse_traceback.py`, `register_agents.py`, `doctor.py`, `checkpoint.py`, `bundle_release.py`, `sync_state.py`, `generate_gate_review.py`).

### 2.2. Canonical Artifact Path (`docs/specs/<feature-slug>/`)
- Mọi artifact SDLC (`prd.md`, `ui_ux_spec.md`, `erd.mermaid`, `security_architecture.md`, `plan.md`, `openapi.yaml`, `test-report.md`, `test_summary.json`, `review-report.md`, `uat_checklist.md`, `USER_MANUAL.md`, `DEPLOYMENT.md`, `review_gate_*.md`) **bắt buộc lưu tập trung tại `docs/specs/<feature-slug>/`**.

---

## 3. Hệ Quả (Consequences)
- Loại bỏ `scripts/headless/`, `workspaces/output_project/`, và các OS wrappers rời rạc (chỉ giữ bộ Unified CLI `vibe` / `vibe.bat` / `vibe.ps1` gọi `vibe.py`).
- Remote Agents tập trung 100% ngữ cảnh vào `.agent/`, `config/`, `src/`, `docs/specs/` và `tests/`.
