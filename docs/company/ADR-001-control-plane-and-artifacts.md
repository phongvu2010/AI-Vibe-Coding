# ADR-001: Primary Control Plane & Canonical Artifact Path

- **Status**: ACCEPTED
- **Date**: 2026-11-29
- **Scope**: Toàn bộ hệ sinh thái `AI-Vibe-Coding` (Antigravity 2.0)

---

## 1. Bối Cảnh (Context)

Hệ thống `AI-Vibe-Coding` ban đầu phát triển song song hai cơ chế điều phối:
1. **Antigravity 2.0 Native Subagent Orchestration**: Điều phối trực tiếp qua `AGENTS.md`, `.agent/agents/*.md`, `invoke_subagent` / `send_message`, và `.agent/skills/team-pipeline/SKILL.md`.
2. **Python Programmatic Orchestrator**: Bộ script `scripts/runner.py`, `scripts/agent_factory.py`, `scripts/synthesis_engine.py`, `scripts/fast_track.py`, và `antigravity_workflow.yaml`.

Việc duy trì song song hai control plane và hai thư mục lưu trữ artifact (`docs/specs/<slug>/` và `workspaces/artifacts/`) gây trùng lặp cấu hình, lệch model tier ở các file deprecated (`.agent/subteams/*.md`), và phân tán tài liệu nghiệm thu.

---

## 2. Quyết Định Kiến Trúc (Decision)

### 2.1. Primary Control Plane
- **Primary Control Plane (Mặc định)**: **Antigravity 2.0 Native Orchestration** (`AGENTS.md` + `.agent/agents/*.md` + `.agent/skills/team-pipeline/SKILL.md` + `config/model_router.yaml -> agents_allocation`).
- **Secondary / Headless Bootstrapper**: `scripts/runner.py`, `scripts/agent_factory.py`, `scripts/synthesis_engine.py`, `scripts/fast_track.py`, và `antigravity_workflow.yaml` chỉ đóng vai trò **Headless CI/CD Runner** và **App Factory Bootstrapper** (sinh dự án độc lập vào `workspaces/output_project/`).

### 2.2. Canonical Artifact Path (`docs/specs/<feature-slug>/`)
- Mọi artifact trong vòng đời SDLC (`prd.md`, `ui_ux_spec.md`, `erd.mermaid`, `security_architecture.md`, `plan.md`, `openapi.yaml`, `test-report.md`, `test_summary.json`, `review-report.md`, `uat_checklist.md`, `USER_MANUAL.md`, `DEPLOYMENT.md`, `review_gate_*.md`) **bắt buộc lưu tập trung tại `docs/specs/<feature-slug>/`**.
- Thư mục `workspaces/artifacts/` chỉ giữ lại cho **Headless Runner legacy compatibility** và các báo cáo tạm thời sinh ra bởi công cụ (ví dụ: `workspaces/artifacts/04_quality/htmlcov/`).

---

## 3. Hệ Quả (Consequences)
- Xóa bỏ thư mục deprecated `.agent/subteams/` (đã được thay thế hoàn toàn bởi `.agent/agents/*-squad.md` làm Single Source of Truth).
- `AgentFactory` và `AgentDispatcher` giữ alias mapping ngược trong code để không làm vỡ các CLI scripts và test suite hiện hữu.
- Mọi subagent chỉ cần đọc/ghi một đường dẫn chuẩn duy nhất `docs/specs/<feature-slug>/`.
